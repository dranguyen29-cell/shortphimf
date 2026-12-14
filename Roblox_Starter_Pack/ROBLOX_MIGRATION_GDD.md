# Roblox Starter Pack — PixelDash 3D (Cyber Shrine Runner)

> Tài liệu chuẩn bị chuyển đổi dự án **PixelDash 3D** từ bản thử nghiệm Unity sang **Roblox Studio (Luau)** nhằm tối ưu khả năng xuất bản và kiếm tiền qua **Roblox Developer Exchange (DevEx)**.

---

## 1. Bộ tài nguyên hình ảnh tái sử dụng ngay (`Assets/`)

Tất cả các file `.png` trong thư mục `Assets/` đã được xử lý sạch nền và tối ưu bảng màu qua `agent-sprite-forge`:

| File | Kích thước | Cách dùng trong Roblox Studio |
| :--- | :--- | :--- |
| `tex_track_shrine.png` | `128×128` | Upload qua Asset Manager → gắn vào `Texture` (Face = `Top`) trên các `Part` sàn đường chạy (`StudsPerTileU = 6, StudsPerTileV = 6`). |
| `tex_crate_amber.png` | `128×128` | Gắn lên 6 mặt `Part` hoặc `SurfaceAppearance` cho khối thùng năng lượng phá được bằng Dash Slash. |
| `tex_hazard_barrier.png` | `128×128` | Gắn lên chướng ngại vật cảnh báo (`LowBarrier`, `FullPillar`, tường cuối ngã rẽ). |
| `prop_torii_gate.png` | `343×256` (RGBA) | Gắn lên `Decal` / `SurfaceGui` (`ImageLabel` nền trong suốt) trên một `Part` không va chạm (`CanCollide = false`) bắc ngang đầu đường và ngã rẽ 90°. |
| `prop_shrine_lantern.png` | `122×256` (RGBA) | Đặt làm trụ đèn trang trí ven đường (`BillboardGui` hoặc `SurfaceGui` + gắn `PointLight` màu `#1CE0D0`). |
| `bg_cyber_shrine.png` | `1280×360` | Dùng làm `Skybox` horizon hoặc `ImageLabel` nền cho Title/Loading Screen. |

---

## 2. Bản đồ chuyển đổi Kiến trúc Unity (C#) → Roblox Studio (Luau)

| Thành phần Unity (`PixelDash3D`) | Tương đương trong Roblox Studio | Lưu ý kỹ thuật khi code Luau |
| :--- | :--- | :--- |
| `PixelHeroController.cs` | `StarterPlayerScripts/RunnerController.client.luau` | Dùng `UserInputService` (hỗ trợ cả Phím, Chuột, và Mobile Swipe `TouchSwipe` cho khán giả mobile Roblox) + `RunService.RenderStepped` điều khiển `CFrame` / `LinearVelocity`. |
| `PixelHeroVisual.cs` | `StarterCharacter` (R15 / Blocky R6) + Procedural `Motor6D` / `AnimationTrack` | Tận dụng avatar mặc định của người chơi (tạo động lực mua skin/katana!) hoặc morph sang bộ giáp Cyber Shinobi. |
| `TrackManager.cs` & `TrackSegment.cs` | `ReplicatedStorage/Modules/TrackGenerator.luau` | Tạo các `Model` template cho đoạn thẳng & ngã rẽ 90° trong `ReplicatedStorage`, clone & tái sử dụng (Object Pooling) phía trước người chơi. |
| `GameLoop.cs` & `PlayerSave.cs` | `ServerScriptService/RunService.server.luau` + `DataStoreService` | Mọi điểm số, xu thu thập, xác thực hồi sinh và lưu `BestDistance`/`BestScore` phải kiểm tra ở **Server** để chống hack exploit. |
| `GameShellUI.cs` | `StarterGui/GameHUD` (`ScreenGui`) | Đặt `ResetOnSpawn = false`, hỗ trợ responsive trên cả PC, Tablet và Mobile (70%+ người chơi Roblox dùng Mobile/Tablet!). |

---

## 3. Chiến lược Kiếm tiền (Monetization & DevEx Blueprint)

Để đạt mốc rút tiền đầu tiên (**30,000 Earned Robux = $114–$162 USD** theo tỷ giá DevEx từ 09/2025), thể loại **Action Runner** nên thiết kế các gói bán theo thứ tự ưu tiên giá trị:

### A. Developer Products (Mua lặp lại — Nguồn thu chính)
1. **Instant Revive (Hồi sinh tại chỗ — 15–25 Robux):** Khi đụng vật cản ở kỷ lục cao (ví dụ >150m), hiện popup đếm ngược 5 giây mời hồi sinh giữ nguyên Combo & Quãng đường.
2. **Headstart Mega Dash (20 Robux):** Phóng vọt ngay 100m đầu kèm khiên miễn nhiễm va chạm.
3. **Skip / Double Run Coins (19–49 Robux):** Nhân đôi số tiền thưởng cuối lượt chạy tốt.

### B. Game Passes (Mua 1 lần — Tăng giá trị trung bình/user)
1. **2x Coins Permanent (99 Robux):** Nhân đôi toàn bộ xu nhặt được mãi mãi.
2. **Cyber Katana Pack / VIP Aura (149 Robux):** Giảm hồi chiêu Dash Slash đi 25% + vệt kiếm & hào quang đổi màu.
3. **VIP Magnet (79 Robux):** Tự động hút xu trong phạm vi 3 làn đường.

### C. Vòng lặp giữ chân (Retention — Bắt buộc để thuật toán Roblox đẩy traffic)
- **Daily Rewards (7 ngày):** Tặng xu + skin kiếm ngày thứ 7.
- **Global Top Runners (`OrderedDataStore`):** Đặt bảng xếp hạng 3D ngay khu vực Lobby/Title để kích thích cạnh tranh.
- **Milestone Badges:** Cấp Roblox Badge tự động tại mốc `250m`, `500m`, `1000m` (tăng uy tín game và tỷ lệ quay lại).
