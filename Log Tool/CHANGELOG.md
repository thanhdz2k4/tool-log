# Changelog - Docker Log Viewer Tool

## Cải tiến giao diện mới ✨

### 🖱️ Scrollbars đẹp mắt & mượt mà

**Tính năng:**
- ✅ **Custom scrollbars** với màu gradient tím đẹp mắt
- ✅ **Smooth scrolling** - Cuộn mượt mà với `scroll-behavior: smooth`
- ✅ **Visual indicators** - Shadows để biết có thể scroll
- ✅ **Hover effects** - Scrollbar thumb sáng lên khi hover
- ✅ **Cross-browser** - Hỗ trợ cả Webkit (Chrome, Edge) và Firefox

**Phần có scrollbar:**
- 📜 **Logs output** - Scrollbar chính để xem logs, màu tím gradient
- 📋 **Containers table** - Max height 400px, tự động scroll khi có nhiều containers
- 🎨 **Responsive** - Scrollbar tự động ẩn/hiện khi cần

### 🎨 Hiển thị log theo thời gian

**Tính năng chính:**
- ✅ **Tự động parse timestamps** từ Docker logs (hỗ trợ format ISO 8601: `YYYY-MM-DDTHH:MM:SS.nnnZ`)
- ✅ **Time separators đẹp mắt** - Tự động thêm visual separators giữa các nhóm log cách nhau > 5 phút
- ✅ **Relative time** - Hiển thị thời gian tương đối (vd: "5 phút trước", "2 giờ trước")
- ✅ **Timestamp cho mỗi dòng** - Hiển thị thời gian chính xác (HH:MM:SS) bên cạnh mỗi log entry
- ✅ **Toggle on/off** - Checkbox "⏰ Timestamps" để bật/tắt chế độ này

### 🎯 Cải thiện UX

**Styling mới:**
- 🌟 **Màu sắc tươi sáng hơn** cho timestamps (màu tím gradient)
- 🌟 **Hover effects** mượt mà trên log entries
- 🌟 **Animations** cho time separators (fade-in effect)
- 🌟 **Visual hierarchy** rõ ràng hơn với spacing và colors

**Tính năng error/warning detection:**
- 🔴 **Error logs** - Tự động highlight màu đỏ cho logs có chứa: error, fatal, exception, traceback, panic
- 🟡 **Warning logs** - Tự động highlight màu vàng cho logs có chứa: warn, warning, deprecated

### 📖 Cách sử dụng

1. **Kết nối SSH** vào server như bình thường
2. **Chọn container** từ danh sách
3. **Bật "⏰ Timestamps"** ở toolbar để xem logs với time separators
4. **Tận hưởng** giao diện đẹp mắt và dễ đọc hơn!

### 🔧 Tương thích

- ✅ Hoạt động với Docker logs có timestamp (format ISO 8601)
- ✅ Fallback tự động về chế độ plain text nếu logs không có timestamp
- ✅ Tương thích với tính năng search và highlight hiện có
- ✅ Hoạt động tốt với cả chế độ Follow (-f) real-time streaming

### 💡 Tips

- **Gap threshold**: Logs cách nhau > 5 phút sẽ có time separator
- **Performance**: Tối ưu cho đến 5000 matches khi search
- **Toggle**: Có thể bật/tắt timestamps bất cứ lúc nào mà không mất logs
- **Responsive**: Timestamps thu gọn tự động trên màn hình nhỏ

---

Enjoy! 🚀
