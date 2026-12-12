# CHÍNH SÁCH BẢO MẬT THÔNG TIN VÀ HỖ TRỢ IT

- **Đơn vị ban hành:** Phòng Công nghệ Thông tin & An toàn Thông tin (IT & InfoSec) — NovaTech Việt Nam
- **Mã tài liệu:** IT-POL-04 | **Phiên bản:** 3.1 | **Hiệu lực từ:** 01/01/2026
- **Đối tượng áp dụng:** Toàn thể nhân viên, thực tập sinh và đối tác được cấp quyền truy cập hệ thống của NovaTech.

---

## 1. Chính sách Tài khoản, Mật khẩu và Xác thực (Authentication)

### 1.1. Tiêu chuẩn mật khẩu
- Tất cả tài khoản công ty (Google Workspace, Slack, GitHub, GitLab, AWS/GCP, VPN, HRIS) phải sử dụng mật khẩu mạnh dài tối thiểu **12 ký tự**, bao gồm đủ **4 nhóm ký tự**: chữ hoa, chữ thường, chữ số và ký tự đặc biệt (`!@#$%^&*`).
- Tuyệt đối không dùng chung mật khẩu công ty với các tài khoản cá nhân (Facebook, ngân hàng, thương mại điện tử) và không lưu mật khẩu dạng văn bản thuần (Notepad, Excel, Sticky Notes). Công ty cấp miễn phí tài khoản **1Password Business** cho mọi nhân viên.
- Mật khẩu nhân viên thông thường không bắt buộc đổi định kỳ trừ khi có dấu hiệu nghi ngờ lộ lọt; riêng **tài khoản đặc quyền (Admin, Root, Production DB, SSH Key)** bắt buộc xoay vòng (rotate) mỗi **90 ngày**.

### 1.2. Xác thực đa yếu tố (MFA / 2FA) và Khóa màn hình
- **Bắt buộc bật MFA (2FA)** trên 100% tài khoản công ty ngay trong ngày đầu nhận việc bằng ứng dụng **Google Authenticator** hoặc khóa bảo mật phần cứng **YubiKey** (không dùng SMS OTP cho hệ thống hạ tầng Production).
- Mọi máy tính làm việc phải thiết lập tự động khóa màn hình sau tối đa **5 phút** không thao tác. Nhân viên rời khỏi bàn làm việc (kể cả trong văn phòng) bắt buộc bấm khóa màn hình thủ công (`Win + L` hoặc `Ctrl + Cmd + Q`).

---

## 2. Chính sách Thiết bị, Phần mềm và BYOD

### 2.1. Cấp phát và Bảo vệ Laptop công ty
- Nhân viên chính thức và thử việc được cấp Laptop tiêu chuẩn (MacBook Pro hoặc ThinkPad tùy vai trò).
- Thiết bị công ty bắt buộc cài đặt sẵn công cụ quản lý **MDM (Jamf/Intune)**, phần mềm chống mã độc (**CrowdStrike Falcon**) và bật **mã hóa toàn bộ ổ cứng (FileVault trên macOS / BitLocker trên Windows)**.
- **Nghiêm cấm:** Gỡ bỏ phần mềm bảo mật, tắt tường lửa, chia sẻ laptop công ty cho người thân/người ngoài sử dụng, hoặc cài đặt phần mềm không bản quyền (crack, torrent).
- **Chu kỳ đổi mới thiết bị:** Sau **36 tháng** sử dụng, nhân viên được cấp đổi laptop mới. Nhân viên có thâm niên đủ **36 tháng** được quyền mua lại laptop cũ của mình với giá ưu đãi bằng **20% giá trị mua ban đầu** (sau khi Phòng IT xóa sạch dữ liệu và gỡ MDM).

### 2.2. Chính sách dùng thiết bị cá nhân (BYOD)
- Công ty **không cho phép** sử dụng máy tính cá nhân để tải về mã nguồn (source code), truy cập cơ sở dữ liệu khách hàng hoặc kết nối môi trường Production.
- **Ngoại lệ duy nhất:** Chỉ áp dụng trong tình huống khẩn cấp có phê duyệt bằng văn bản của **Giám đốc An toàn thông tin (CISO)** và chỉ được truy cập thông qua máy trạm ảo (**VDI**) không cho phép copy/download tệp ra máy cá nhân.
- Điện thoại cá nhân được phép cài Slack và Gmail công ty với điều kiện điện thoại có mật khẩu màn hình/sinh trắc học và bật hồ sơ công việc (Work Profile).

---

## 3. Chính sách Mạng, VPN và Làm việc từ xa

- Khi làm việc ngoài văn phòng (WFH, WFA, đi công tác), nhân viên **bắt buộc kết nối VPN công ty (WireGuard / GlobalProtect)** trước khi truy cập các hệ thống nội bộ gồm: GitLab, Jira, Confluence, môi trường Staging, Production và máy chủ dữ liệu nội bộ.
- **Cấm tuyệt đối** xử lý dữ liệu khách hàng hoặc truy cập hệ thống quản trị qua mạng **Wi-Fi công cộng không mật khẩu** (quán cà phê, sân bay, khách sạn) khi chưa bật VPN công ty; ưu tiên dùng 4G/5G phát từ điện thoại cá nhân.
- Không cắm USB, ổ cứng di động lạ không rõ nguồn gốc vào máy tính công ty. Các cổng USB lưu trữ trên máy nhân viên khối Vận hành/Tài chính bị khóa mặc định theo chính sách MDM (cần mở tạm thời phải gửi ticket IT duyệt).

---

## 4. Phân loại Dữ liệu và Quy định Sử dụng Công cụ AI (GenAI Policy)

### 4.1. 4 cấp độ phân loại dữ liệu
1. **Công khai (Public):** Thông cáo báo chí, nội dung website, tài liệu tuyển dụng công khai.
2. **Nội bộ (Internal):** Sổ tay nhân viên, quy trình vận hành chung, thông báo nội bộ.
3. **Mật (Confidential):** Mã nguồn phần mềm, hợp đồng thương mại, bảng lương, báo cáo tài chính chưa công bố, tài liệu kiến trúc hệ thống.
4. **Tuyệt mật (Restricted):** Dữ liệu định danh cá nhân khách hàng (PII: CCCD, thẻ thanh toán, hồ sơ y tế), khóa bí mật (API Key, Private Key, Secret Token), thông tin lỗ hổng bảo mật chưa vá.

### 4.2. Quy định sử dụng AI tạo sinh (ChatGPT, Gemini, Claude, DeepSeek...)
- **Nghiêm cấm tuyệt đối** sao chép, dán hoặc tải lên bất kỳ dữ liệu cấp **Mật (Confidential)** và **Tuyệt mật (Restricted)** — đặc biệt là mã nguồn độc quyền, API key, thông tin PII khách hàng, bảng lương — vào các công cụ AI công cộng bản miễn phí hoặc tài khoản cá nhân (như ChatGPT Free, Gemini cá nhân, DeepSeek công cộng).
- **Công cụ AI được phép sử dụng cho công việc:** Nhân viên chỉ được phép dùng các tài khoản bản quyền doanh nghiệp do công ty cấp đã ký thỏa thuận **Zero Data Retention / tắt huấn luyện mô hình**, bao gồm: **Google Workspace Gemini Enterprise** và **GitHub Copilot Business**.
- Mọi mã nguồn hoặc nội dung do AI sinh ra bắt buộc phải được **con người kiểm duyệt (Code Review / Peer Review)** trước khi đưa vào sản phẩm hoặc gửi khách hàng.

---

## 5. Hỗ trợ IT Helpdesk (SLA) và Báo cáo Sự cố Bảo mật

### 5.1. Kênh liên hệ IT Helpdesk và Cam kết thời gian xử lý (SLA)
- **Kênh tiếp nhận yêu cầu:**
  - Cổng Ticket: `https://helpdesk.novatech.vn` (ưu tiên cho mọi yêu cầu cấp quyền, cài phần mềm).
  - Email: `it-support@novatech.vn` | Kênh Slack: `#it-helpdesk`.
  - Hotline nội bộ (giờ hành chính 08:30–17:30): **1900-8888 (nhánh 1)**.
- **Cam kết thời gian phản hồi và xử lý (SLA):**
  - **Mức P1 (Khẩn cấp):** Gián đoạn hệ thống toàn công ty, nghi ngờ tấn công mạng/mã độc, lộ dữ liệu nhạy cảm — phản hồi trong **15 phút**, xử lý cô lập/khắc phục tạm thời trong **2 giờ** (hỗ trợ 24/7).
  - **Mức P2 (Cao):** Hỏng laptop không làm việc được, khóa tài khoản/MFA, lỗi VPN diện rộng — phản hồi trong **1 giờ**, xử lý trong **4 giờ làm việc**.
  - **Mức P3 (Thông thường):** Yêu cầu cài phần mềm có bản quyền, cấp quyền truy cập repo/folder, nâng cấp RAM/phụ kiện — phản hồi trong **4 giờ làm việc**, xử lý trong **24 giờ làm việc**.

### 5.2. Quy trình báo cáo sự cố bảo mật (Incident Reporting)
- Nếu nhân viên phát hiện **mất laptop/điện thoại công ty**, vô tình **nhấp vào liên kết lừa đảo (Phishing)**, gửi nhầm email chứa dữ liệu khách hàng, hoặc làm lộ API key trên GitHub công khai:
  - Phải báo ngay cho Đội An toàn thông tin qua email `security@novatech.vn`, Slack `#security-alert` hoặc **Hotline bảo mật 24/7: 1900-8888 (nhánh 9)** trong vòng **tối đa 1 giờ** kể từ khi phát hiện.
- **Chính sách không trừng phạt (Blameless Reporting):** Nhân viên chủ động báo cáo sự cố trung thực và kịp thời trong khung thời gian quy định sẽ **không bị xử phạt kỷ luật hành chính**; ngược lại, hành vi cố tình che giấu sự cố hoặc tự ý xóa log sẽ bị xử lý kỷ luật ở mức cao nhất (sa thải).
