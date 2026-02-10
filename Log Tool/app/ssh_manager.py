from __future__ import annotations

import json
import shlex
import threading
from typing import Any, TypedDict

import paramiko


class SSHCommandError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        exit_status: int | None = None,
        stdout: str = "",
        stderr: str = "",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.exit_status = exit_status
        self.stdout = stdout
        self.stderr = stderr

    def __str__(self) -> str:  # pragma: no cover
        detail = self.message
        if self.exit_status is not None:
            detail += f" (exit_status={self.exit_status})"
        extra = self.stderr.strip() or self.stdout.strip()
        if extra:
            if len(extra) > 2000:
                extra = extra[:2000] + "\n...(truncated)"
            detail += f"\n{extra}"
        return detail


class DockerContainer(TypedDict):
    id: str
    name: str
    image: str
    status: str
    ports: str


class SSHManager:
    def __init__(
        self,
        *,
        host: str,
        username: str,
        password: str,
        port: int = 22,
        use_sudo: bool = True,
        connect_timeout_s: float = 12.0,
    ) -> None:
        self.host = host.strip()
        self.username = username.strip()
        self.password = password
        self.port = port
        self.use_sudo = use_sudo
        self.connect_timeout_s = connect_timeout_s

        self._client: paramiko.SSHClient | None = None
        self._lock = threading.Lock()

    def connect(self) -> None:
        with self._lock:
            if self._client is not None:
                return

            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            client.connect(
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                timeout=self.connect_timeout_s,
                auth_timeout=self.connect_timeout_s,
                banner_timeout=self.connect_timeout_s,
                look_for_keys=False,
                allow_agent=False,
            )
            self._client = client

    def disconnect(self) -> None:
        with self._lock:
            if self._client is None:
                return
            try:
                self._client.close()
            finally:
                self._client = None

    def _require_client(self) -> paramiko.SSHClient:
        if self._client is None:
            raise SSHCommandError("Chưa kết nối SSH.")
        return self._client

    @staticmethod
    def _q(value: str) -> str:
        return shlex.quote(value)

    def _wrap_command(self, command: str, *, use_sudo: bool) -> tuple[str, str | None, bool]:
        if not use_sudo:
            return command, None, False

        sudo_cmd = f"sudo -S -p '' {command}"
        # Send password multiple times to avoid hanging when sudo prompts again.
        stdin_data = f"{self.password}\n" * 3
        return sudo_cmd, stdin_data, True

    def exec_command(
        self,
        command: str,
        *,
        timeout_s: float | None = 30.0,
        use_sudo: bool | None = None,
    ) -> str:
        effective_use_sudo = self.use_sudo if use_sudo is None else use_sudo
        full_cmd, stdin_data, get_pty = self._wrap_command(command, use_sudo=effective_use_sudo)

        try:
            with self._lock:
                client = self._require_client()
                stdin, stdout, stderr = client.exec_command(full_cmd, get_pty=get_pty, timeout=timeout_s)
                if stdin_data is not None:
                    try:
                        stdin.write(stdin_data)
                        stdin.flush()
                    finally:
                        try:
                            stdin.close()
                        except Exception:
                            pass

                out = stdout.read().decode(errors="replace")
                err = stderr.read().decode(errors="replace")
                exit_status = stdout.channel.recv_exit_status()
        except Exception as exc:  # pragma: no cover
            raise SSHCommandError(f"Lỗi khi chạy lệnh qua SSH: {exc}") from exc

        if exit_status != 0:
            raise SSHCommandError(
                "SSH command failed.",
                exit_status=exit_status,
                stdout=out,
                stderr=err,
            )
        return out

    def list_containers(self) -> list[DockerContainer]:
        raw = self.exec_command("docker ps --format '{{json .}}'")
        containers: list[DockerContainer] = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item: dict[str, Any] = json.loads(line)
            except json.JSONDecodeError:
                continue

            containers.append(
                {
                    "id": str(item.get("ID", "")),
                    "name": str(item.get("Names", "")),
                    "image": str(item.get("Image", "")),
                    "status": str(item.get("Status", "")),
                    "ports": str(item.get("Ports", "")),
                }
            )
        return containers

    def get_logs(self, container_id: str, *, tail: int = 200) -> str:
        tail = max(1, min(5000, int(tail)))
        cmd = f"docker logs --tail {tail} {self._q(container_id)} 2>&1"
        return self.exec_command(cmd, timeout_s=60.0)

    def open_logs_stream(self, container_id: str, *, tail: int = 200) -> paramiko.Channel:
        tail = max(1, min(5000, int(tail)))
        cmd = f"docker logs --tail {tail} -f {self._q(container_id)} 2>&1"
        full_cmd, stdin_data, get_pty = self._wrap_command(cmd, use_sudo=self.use_sudo)

        with self._lock:
            client = self._require_client()
            transport = client.get_transport()
            if transport is None or not transport.is_active():
                raise SSHCommandError("SSH transport không hoạt động.")
            channel = transport.open_session()
            if get_pty:
                channel.get_pty()
            channel.exec_command(full_cmd)
            if stdin_data is not None:
                channel.send(stdin_data)
        return channel
