# VBot Assistant cho Home Assistant

Custom component kết nối một hoặc nhiều loa VBot với Home Assistant qua MQTT và API.

Phiên bản hiện tại: `1.27.0`.

Chọn loa Echo trên VBot Ultimate Card để tìm nhạc từ YouTube, Zing MP3 hoặc thư viện VBot Server. Khi cập nhật, chép cả thư mục custom_components/vbot_assistant gồm echo_catalog.py và echo_playlists.py, khởi động lại Home Assistant và tải lại trang.

### Playlist dùng chung với Echo

Cần bản Echo có API `/api/playlists`. Mở **Media → Playlist**, tạo hoặc chọn danh sách, sau đó nhấn **+** cạnh bài trong **Khám phá âm nhạc**. Thẻ và WebUI đọc cùng dữ liệu trên từng loa, tối đa 20 danh sách, mỗi danh sách 50 bài. Khi đang mở mục Playlist, thẻ kiểm tra thay đổi mỗi 15 giây. Chọn **Làm mới** để đọc ngay.

Có thể đổi tên, sắp xếp và xóa bài trên cả hai giao diện. Khi xóa playlist, danh sách cũng mất trên loa. Danh sách dùng YouTube, Zing MP3 và thư viện máy chủ có thể phát qua VBot Server. Với playlist chứa tệp nội bộ, phát từ WebUI Echo và giữ trang mở.

### Liên kết Amazon Echo Dot / Echo 2

Trên WebUI loa, mở **Điều Khiển → Kích hoạt MQTT**, chọn cùng broker với Home Assistant và lưu cấu hình. Trong Home Assistant, chọn **Amazon Echo Dot / Echo 2 Client**, nhập đúng tên Client MQTT của loa và địa chỉ dạng `192.168.1.40:8081`. Để trống API Key loa chủ. Sau khi cập nhật custom, khởi động lại Home Assistant rồi mở lại hộp thoại thêm thiết bị.

Echo có 47 thực thể. Bản 1.22.0 bổ sung điều khiển Bluetooth và AirPlay 2, trạng thái liên kết Gamer92000, AirPlay và nguồn âm thanh. Khi chưa cài plugin AirPlay 2, công tắc tương ứng có thể báo không khả dụng.

Echo Build 9 vẫn dùng được với custom này. Từ Build 10, loa gửi ảnh bìa qua MQTT khi nguồn nhạc cung cấp ảnh được hỗ trợ. Khi thiếu ảnh, trình phát dùng logo VBot. Với Multiroom, thông tin nghệ sĩ, thời lượng và vị trí phát phụ thuộc vào dữ liệu loa chủ gửi.

Thẻ VBot Ultimate Card giữ tiêu đề bạn đã đặt và hiển thị các mục Media, Multiroom, Điều khiển và Trạng thái. Giữ nguyên thiết bị đã liên kết khi nâng cấp để các tự động hóa tiếp tục dùng các ID hiện có.

- Bản **1.18.1** gộp cập nhật chương trình và WebUI vào một thực thể và một nút cho mỗi loa. Nếu tự động hóa đang dùng ID cập nhật giao diện cũ, hãy chuyển sang ID cập nhật chương trình.

- Bản **1.18.0** bổ sung service **`vbot_assistant.alert`** (chuông báo & cảnh báo khẩn cấp kèm TTS/LED/nhạc chuông MP3 tùy chỉnh), thêm **Device Trigger** cho nút cứng đỉnh loa (`short`/`double`/`triple`/`long`) và báo thức (`alarm_triggered`), mở rộng thực thể điều khiển cùng Lovelace Card (`vbot-ultimate-card.js`), và sửa lỗi Config Flow trùng phiên khám phá Zeroconf (`already_in_progress`).
- Bản **1.17.0** tích hợp nguồn phát **Spotify Connect** (`spotify`) vào `select` **Nguồn Phát Media / Chuyển nguồn phát đầu vào** và đồng bộ đầy đủ `media_player` qua MQTT (hiển thị tên bài hát, nghệ sĩ, album, ảnh bìa, thời lượng, vị trí phát, trạng thái `muted`, tua bài `Seek`, `Play/Resume`, `Pause`, `Stop`, `Next`, `Previous`).
- Bản **1.16.1** bổ sung nút **Đồng Bộ `Home_Assistant.json`** (`button.{device}_hass_json_sync`) cho loa chủ VBot để làm mới danh sách thực thể ngay từ Home Assistant hoặc Automation.
- Bản **1.16.0** đồng bộ Media Player với **DLNA Renderer** (metadata, ảnh bìa, tua bài, Next/Previous theo capability và chọn nguồn khi có phiên hoạt động).
- Bản **1.14.9** đồng bộ toàn diện tính năng điều khiển Media cho ESP32 Client tương đương Loa VBot Chủ: Mở rộng đầy đủ `supported_features` cho `media_player` ESP32 Client (Next, Previous, Play, Pause, Stop, Mute/Unmute, Volume Slider), tự động điều khiển đồng bộ cả Bluetooth từ ESP32 thường, Playlist thẻ nhớ lẫn luồng phát media trực tiếp qua MQTT.
- Bản **1.14.8** nâng cấp toàn diện tab Bluetooth trên Lovelace Card (vbot-ultimate-card.js) cho cả ESP32 Client và Loa Chủ, tự động nhận diện thiết bị kết nối, hiển thị metadata thời gian thực và cụm nút điều khiển Bluetooth chuyên dụng.
- Bản **1.14.7** thêm điều khiển LED RGB và hiệu ứng cho ESP32 VBot Client qua MQTT, đồng thời tạo entity Light trong Home Assistant.
- Bản **1.14.6** gộp các lần đổi màu, độ sáng và hiệu ứng LED; chỉ gửi trạng thái sau 0,5 giây ngừng thao tác. Tắt LED vẫn được gửi ngay.

- Bản **1.14.4** sửa tương thích tra cứu thiết bị trên Home Assistant 2026.8 và giữ nguyên đầu ra Bluetooth khi nhận kết quả scan. Cập nhật cả `Api_MQTT.py` và `VBot_MQTT.py` phía loa để nhận các sửa lỗi phản hồi lệnh và đồng bộ MQTT; nếu phát hành `.so`, cần build lại hai module này.

### Bluetooth (loa VBot)

- Từ **1.14.3**, **Chuyển nguồn phát đầu vào** hiển thị từng điện thoại dạng `Bluetooth {tên thiết bị}`; tên trùng sẽ thêm MAC. Chọn thiết bị gửi đúng MAC qua MQTT và nhận lại trạng thái từ VBot/WebUI. Cần cập nhật mã nguồn VBot cùng bản custom; nếu dùng bản VBot cũ vẫn có nguồn Bluetooth chung.
- Tab **Bluetooth** hiển thị thiết bị đang kết nối với nút **Ngắt kết nối** bên cạnh. Nhấn **Quét thiết bị** để xem danh sách, **Ghép đôi** nếu là thiết bị mới rồi **Kết nối**. Danh sách tự cập nhật theo trạng thái loa, không tự quét định kỳ.
- Mỗi thiết bị có loại, trạng thái âm thanh và dấu **Đang làm đầu ra** khi được chọn. Thao tác hiển thị tiến trình, xác nhận hoặc lý do thất bại theo loa đang điều khiển.
- Ô Bluetooth trong Media tính cả điện thoại và loa/tai nghe. Khi có hơn hai thiết bị, hiện thông báo gọn với số lượng; nhấn ô để mở tab Bluetooth.
- Tab **Trạng Thái** chia nhóm mở/thu **Mạng và kết nối**, **Âm thanh và nguồn phát**, **Hệ thống và phiên bản**. Cảnh báo từ thực thể được đưa lên trên; thiết bị Bluetooth chưa kết nối không bị coi là lỗi hệ thống.
- Thứ tự tab: **Media | Equalizer | Multiroom | Bluetooth | Điều Khiển | Trạng Thái**. Các công tắc A2DP vẫn là entity Home Assistant; không hiển thị trong tab Bluetooth.
- Tab **Media** có **Chuyển nguồn phát đầu vào**, bên dưới là **Chuyển nguồn phát đầu ra**. Đầu ra chỉ liệt kê loa/tai nghe đã ghép đôi và đang kết nối âm thanh.
- Cần cập nhật cả mã nguồn VBot và custom component rồi khởi động lại VBot/Home Assistant. Hai công tắc được lưu tại `Config.json → bluetooth → a2dp_sink_active/a2dp_source_active`; cấu hình cũ thiếu khóa mặc định bật cả hai.
- Trạng thái xác nhận qua MQTT, dùng chung chính sách đầu ra với WebUI. Tắt A2DP không tắt Bluetooth PAN hoặc xóa ghép đôi. Dịch vụ Bluetooth vẫn cần chạy để quản lý kết nối.

### Tab Multiroom

- Chọn loa chủ ở **Loa đang điều khiển**, mở tab **Multiroom**, tích thêm loa rồi nhấn **Áp dụng nhóm loa**. Loa chủ luôn được chọn.
- Chỉnh âm lượng riêng của từng loa bằng thanh kéo. Danh sách chỉ nhận loa VBot có hỗ trợ ghép nhóm; loa mất kết nối bị khóa.
- Chọn nhóm đã lưu trên loa rồi dùng nút bắt đầu; các nút tạm dừng, tiếp tục và ngắt nhóm nằm cùng tab.
- **Rời nhóm / Phát về loa** tách loa đang chọn; nếu là loa chủ thì dừng cả nhóm. Có xác nhận trước khi thực hiện.
- Trạng thái lấy từ Home Assistant/MQTT sau khi loa xác nhận, không giả lập thành công và không mở thêm kết nối thăm dò. Loa chưa được thêm vào tích hợp Home Assistant sẽ chưa xuất hiện.
- Sau khi cập nhật, khởi động lại Home Assistant rồi tải lại trang. Tài nguyên Lovelace được cập nhật tự động ở chế độ lưu trữ giao diện; chế độ tài nguyên YAML cần cập nhật URL theo hướng dẫn bên dưới.

## VBot Ultimate Card

Thẻ Lovelace duy nhất với chọn loa, các tab Media, Multiroom, Equalizer, Điều khiển và Trạng thái. Tự khám phá entity theo thiết bị VBot trong registry Home Assistant; hỗ trợ entity đã đổi tên, preset EQ động và các select/button/text tùy chỉnh mà tích hợp đã cung cấp.

1. Cập nhật toàn bộ `custom_components/vbot_assistant` vào `/config/custom_components/vbot_assistant`, khởi động lại Home Assistant.
2. Từ bản 1.13.1, tích hợp tự thêm tài nguyên **JavaScript module** và tự cập nhật URL theo phiên bản khi Home Assistant khởi động. URL cũ trùng của chính thẻ được gộp lại; không cần nhập URL thủ công. Tải lại hoàn toàn trang sau khi cập nhật.
3. Thêm thẻ **VBot Ultimate Card** trong danh sách thẻ, hoặc dùng YAML:

```yaml
type: custom:vbot-ultimate-card
title: VBot Ultimate
```

Nếu quản lý tài nguyên Lovelace bằng YAML, thêm hoặc cập nhật trong `configuration.yaml` (gộp vào mục `lovelace` đang có), rồi tải lại tài nguyên/khởi động lại Home Assistant:

```yaml
lovelace:
  resource_mode: yaml
  resources:
    - url: /vbot_assistant/vbot-ultimate-card.js?v=1.18.0
      type: module
```

Tích hợp không tự sửa YAML. Nếu đăng ký tự động gặp lỗi, Home Assistant ghi log và các điều khiển loa vẫn tiếp tục khởi tạo; có thể thêm URL trên trong Dashboard → Resources, loại **JavaScript module**.

Đổi tên “VBot Ultimate”: Chỉnh sửa dashboard → Chỉnh sửa thẻ → trường **Tiêu đề**, nhập tên mới rồi Lưu. Trong YAML chỉ cần đổi `title`, ví dụ `title: Loa thông minh của tôi`. Tiêu đề này độc lập với tên thiết bị/loa.

Không cần khai báo entity_id. Tùy chọn `device_id` là ID thiết bị **Home Assistant**, giúp chọn loa ban đầu; không phải MQTT client ID. Tùy chọn `entities` là danh sách entity_id muốn hiển thị nếu cần giới hạn. Entity đã ẩn hoặc vô hiệu hóa không được tự đưa vào thẻ. Chức năng không được loa cung cấp sẽ không có điều khiển; trạng thái unavailable sẽ khóa thao tác.

Tab Điều khiển và Trạng thái có vùng cuộn riêng bằng chuột, cảm ứng hoặc bàn phím. Chiều cao lấy theo nội dung Media với các mục mở rộng thu gọn. Vị trí cuộn được giữ riêng cho từng loa/tab trong phiên hiện tại, không nhảy về đầu khi nhận trạng thái mới.

Từ 1.12.8, cập nhật trạng thái giữ nguyên khung thẻ và phần tử cuộn trong DOM, không thay toàn bộ cây HTML sau mỗi sự kiện. Chỉ những nội dung/thuộc tính thay đổi được vá lại để không làm gián đoạn cuộn đang diễn ra.

Từ 1.13.1, trong lúc cuộn thẻ/trang, bản vá DOM được hoãn đến khi dừng cuộn khoảng 0,6 giây, rồi áp dụng trạng thái mới nhất. Không chặn wheel/touch/scroll của trang, không gán lại scrollTop trong cập nhật thông thường, không ghi lại chiều cao nếu không đổi. Chỉ khôi phục vị trí đã nhớ khi chuyển tab hoặc loa. Có thể kiểm tra phiên bản JS thực sự đang nạp trong Console bằng `customElements.get('vbot-ultimate-card').version`; phiên bản này phải là `1.26.0`. Nếu còn bản cũ, kiểm tra resource trùng và tải lại hoàn toàn trang/ứng dụng HA.

Loa chọn trong thẻ được giữ khi cập nhật trạng thái và được nhớ trên trình duyệt sau khi tải lại trang. Bộ nhớ tách theo tài khoản HA, trang và cấu hình thẻ; nếu có nhiều thẻ giống hệt nhau muốn nhớ loa riêng, đặt `storage_key` khác nhau cho từng thẻ. Nếu trình duyệt chặn localStorage, lựa chọn vẫn giữ trong phiên hiện tại. Không tự chuyển sang loa khác nếu loa đã chọn tạm mất kết nối.

Thanh **Âm lượng loa** và select **Nguồn phát Media** nằm ngay trong khung trình phát, dưới các nút trước/tạm dừng/tiếp. Các select quản trị logs/Assist nằm trong tab Điều khiển; nhóm và nút Multiroom nằm trong tab Multiroom riêng. **Playlist**, **Phát thông báo — TTS** và **Khám phá âm nhạc** có thể mở/thu gọn riêng, mặc định thu gọn và giữ trạng thái mở khi cập nhật dữ liệu. Playlist có danh sách động và nút Phát playlist; TTS tự lưu nội dung rồi phát bằng nút Phát TTS. Lỗi lưu hoặc đổi loa giữa chừng sẽ không phát tiếp nội dung cũ. Nội dung TTS nháp chỉ giữ trong bộ nhớ thẻ cho từng loa, không lưu localStorage.

Tab Media có ảnh bìa và nền theo bài hát, thời gian phát/tổng thời lượng và thanh tua nếu loa công bố khả năng SEEK. Nguồn trực tiếp không có thời lượng sẽ hiển thị thông báo tương ứng. Đồng hồ tiến trình chỉ chạy trong trình duyệt khi tab Media hiện và loa đang phát, không gửi lệnh MQTT định kỳ; tự dừng khi bỏ thẻ hoặc ẩn trang.

Hàng trên cùng khung phát hiển thị **Bluetooth** (trạng thái và tên thiết bị khi đang kết nối) và **Multiroom** (đã/chưa kết nối). Dữ liệu lấy từ sensor Bluetooth và thuộc tính media player của chính loa. Khi ngắt Bluetooth sẽ ẩn tên cũ. Nếu entity bị ẩn, không có dữ liệu hoặc unavailable, hiển thị “Chưa có trạng thái” thay vì suy đoán đã ngắt. Không thêm kết nối MQTT/SSE riêng cho hai trạng thái này.

Các nút icon: mic (bật/tắt microphone, độc lập với mute âm thanh loa), Wakeup, lặp nhạc và hội thoại nếu loa có entity tương ứng. Wakeup trên loa chủ dùng switch yêu cầu đánh thức với `turn_on`, trên client dùng button `press`. Các tác vụ khác vẫn có ở tab Điều khiển; phần mở rộng trong Media hiển thị TTS, URL nhạc, lệnh tùy chỉnh và tác vụ có sẵn.

**Tìm nhạc**: chọn YouTube, Zing MP3, NhacCuaTui, Podcast hoặc tất cả nguồn, nhập từ khóa và nhấn kính lúp/Enter. Các nguồn được lấy từ Media Browser của chính loa đã chọn. Có thể duyệt Local, Playlist, Radio hoặc cache các nguồn và phát trực tiếp kết quả. Chỉ tìm khi người dùng yêu cầu; kết quả trễ của loa cũ bị bỏ qua khi đổi loa. API key của VBot vẫn nằm trong backend tích hợp, không đưa vào JavaScript. Cần cấu hình URL API và quyền truy cập Media API của loa trong tích hợp.

Bản nâng cấp Media `1.12.0` chỉ cần cập nhật custom component trong Home Assistant và resource JS, không cần sửa/build thư viện âm thanh trên loa. Restart Home Assistant, sửa URL resource sang phiên bản mới rồi Ctrl+F5. Không thêm đồng thời nhiều phiên bản resource của cùng thẻ.

EQ có 6 thanh 100 Hz, 250 Hz, 630 Hz, 1,6 kHz, 4 kHz, 10 kHz, cùng Preamp và Wet/Dry. Kéo thanh chỉ gửi khi thả tay, dùng `number.set_value`; preset dùng `select.select_option`. VBot hợp nhất từng dải dưới khóa file để không ghi đè các dải vừa chỉnh. Trạng thái nhận lại qua MQTT và đồng bộ WebUI bằng SSE hiện có. Chọn chế độ không đổi mẫu mặc định sau reboot. Thẻ không tự tạo chức năng mới hoặc entity chưa được tích hợp hỗ trợ.

Cần backend VBot mới có MQTT EQ `action=apply`, VBot đang chạy và MQTT kết nối. Chỉ cập nhật các file `.py`/PHP/JS, **không cần build lại thư viện EQ native**. Nếu chạy module root dạng `.so`, build lại `VBot_MQTT.py` và `Api_MQTT.py`. Công tắc EQ vẫn bật trong Config.php của loa. Khi EQ đang tắt, vẫn chỉnh/lưu thông số được nhưng chưa nghe hiệu ứng.

Thẻ chạy nội bộ, theo theme sáng/tối Home Assistant, không tải thư viện ngoài, không giữ API key và không tạo thêm polling/SSE. Nút tác vụ cần xác nhận trước khi thực hiện. Text được lưu bằng nút Lưu rồi sử dụng nút tác vụ tương ứng (ví dụ TTS, URL nhạc, lệnh tùy chỉnh).

Nếu registry không truy cập được, kiểm tra quyền tài khoản HA và nhấn nút khám phá lại. Tài liệu API frontend: [Custom cards](https://developers.home-assistant.io/docs/frontend/custom-ui/custom-card/).

Yêu cầu Home Assistant **2026.8.0 trở lên** vì Media Browser Search sử dụng API
tìm kiếm media mới của Home Assistant.

## Chức năng

- Media Player: play, pause, resume, stop, next, previous, seek, volume và mute.
- Đồng bộ tên bài, nguồn phát, nghệ sĩ, album, ảnh bìa, thời lượng và trạng thái online.
- Điều khiển nhạc nội bộ, playlist, AirPlay và Bluetooth theo khả năng của từng nguồn.
- Media Browser riêng cho từng VBot: duyệt nhạc local, playlist, radio và tìm
  kiếm Zing MP3, YouTube, NhacCuaTui, Podcast qua API WebUI hiện có.
- Phát TTS bằng Text + Button hoặc service `vbot_assistant.say`.
- Dùng VBot làm Conversation Agent cho Home Assistant Assist.
- Assist hỗ trợ khai báo tiếng Việt/tiếng Anh; chọn ngôn ngữ pipeline phù hợp
  với ngôn ngữ đang cấu hình trên VBot để nhận diện các lệnh cục bộ.
- Cả `chatbot` và `processing` qua Assist đều trả văn bản kết quả từ VBot;
  Home Assistant xử lý phần đọc phản hồi, tránh đọc cùng câu trên cả hai bên.
  Cần cập nhật backend VBot có hỗ trợ `response_type: text`.
- Lỗi xác thực, timeout hoặc phản hồi không hợp lệ được báo là lỗi Assist;
  HTTP 401 khởi chạy xác thực lại integration.
- Điều khiển các switch cấu hình VBot, âm lượng, LED và nguồn nội dung.
- Hiển thị phiên bản chương trình/giao diện VBot và kiểm tra cập nhật.
- Hiển thị Update Entity trong `/config/updates` với ngày phát hành và phiên bản.
- Theo dõi MQTT availability; entity điều khiển tự chuyển `unavailable` khi loa
  hoặc broker mất kết nối và phục hồi sau khi đồng bộ lại trạng thái.
- Kiểm tra phiên bản/capabilities Media API riêng cho từng loa và ghi cảnh báo
  vào Home Assistant log khi thiết bị cần cập nhật.
- Hỗ trợ nhiều loa; mỗi loa được phân biệt bằng MQTT Client Name.

## Yêu cầu

1. VBot và Home Assistant truy cập được cùng MQTT Broker.
2. MQTT Broker đã được cấu hình và bật trong `Config.json` của từng loa.
3. Mỗi loa phải có `mqtt_client_name` riêng, ví dụ `VBot_Phong_Khach`.
4. API VBot phải truy cập được từ Home Assistant, ví dụ `192.168.1.20:5002`.
5. Muốn dùng Media Browser, loa chủ phải có bản
   `html/includes/php_ajax/Media_Player_Search.php` tương thích Media API v2.
6. Nếu bật `api.auth.active`, API key trong Config Entry phải trùng với
   `api.auth.api_key` của `Config.json` trên đúng loa đó.

## Loại thiết bị và URL API

Khi thêm thủ công, chọn đúng loại thiết bị. Có thể nhập URL có hoặc không có
`http://` và có hoặc không có dấu `/` cuối:

| Loại thiết bị | Ví dụ nhập | URL được sử dụng |
|---|---|---|
| Loa chủ VBot | `192.168.1.10` | `http://192.168.1.10:5002` |
| Amazon Echo Dot / Echo 2 Client | `192.168.1.40` | `http://192.168.1.40:8081` |
| Phicomm R1 Client | `192.168.1.20` | `http://192.168.1.20:8081` |
| ESP32/ESP32-S3 Client | `192.168.1.30` | `http://192.168.1.30` |

Nếu đã nhập port riêng, integration giữ nguyên port đó. ESP32 mặc định dùng
HTTP cổng 80 nên không tự thêm port.

Thiết bị thêm thủ công mặc định giữ URL cố định. Thiết bị thêm bằng mDNS mặc
định bật **Tự động cập nhật URL API qua mDNS**. Có thể thay đổi chế độ này
trong phần **Cấu hình** của Config Entry.

Các entity thuộc nhóm chẩn đoán:

- `URL API Hiện Tại`
- `Nguồn URL API`
- `Lần Cập Nhật URL Qua mDNS`

Khi mDNS phát hiện cùng `device_id` ở IP mới, integration cập nhật entry hiện
có và reload các entity; không tạo thêm thiết bị trùng. Trước khi đổi URL,
integration gọi API địa chỉ mới để xác thực API key, loại thiết bị và
`mqtt_client_name`. Nếu xác thực thất bại, URL cũ được giữ nguyên.

Thông tin kết nối được thay đổi bằng **Reconfigure/Cấu hình lại**:

- URL API/IP/hostname.
- API key.
- Tự động cập nhật URL qua mDNS.

Options chỉ lưu tùy chọn hành vi, không lưu URL hoặc API key. Khi lưu
Reconfigure thành công, Home Assistant cập nhật Config Entry và reload
integration mà không làm mất thiết bị/entity hiện có.

## Cài đặt bằng HACS

1. Vào **HACS → Kho lưu trữ tùy chỉnh**.
2. Thêm `https://github.com/marion001/VBot_Offline_Custom_Component`.
3. Chọn loại **Integration** và tải VBot Assistant.
4. Khởi động lại Home Assistant.
5. Vào **Cài đặt → Thiết bị & dịch vụ → Thêm tích hợp → VBot Assistant**.
6. Nhập MQTT Client Name và URL API của loa.

URL API chấp nhận các dạng:

```text
192.168.1.20:5002
http://192.168.1.20:5002
https://vbot.example.com
```

Khi nâng cấp từ phiên bản cũ, Config Entry được migration tự động lên schema
version 4. Entry cũ được giữ ở chế độ URL thủ công để tránh thay đổi địa chỉ
ngoài ý muốn; URL/API key được chuyển về `ConfigEntry.data`, còn tùy chọn hành
vi nằm trong `ConfigEntry.options`. Không cần xóa và thêm lại integration.

## Thêm nhiều loa

Thêm một config entry cho mỗi loa. MQTT Client Name phải đúng với cấu hình của loa:

```text
VBot_Phong_Khach
VBot_Phong_Ngu
VBot_Nha_Bep
```

Không dùng chung MQTT Client Name cho nhiều loa.

## Media Player

Entity được tạo có dạng:

```text
media_player.media_player_vbot_phong_khach
```

Tên entity thực tế có thể khác nếu Home Assistant đã từng tạo entity trước đó. Hãy kiểm tra trong **Cài đặt → Thiết bị & dịch vụ → Thực thể**.

Các chức năng được hỗ trợ:

| Chức năng | Nhạc nội bộ | AirPlay | Bluetooth |
|---|---:|---:|---:|
| Play/Pause/Stop | Có | Theo backend | Theo backend |
| Volume | Có | Có | Có |
| Mute/Unmute | Có | Có | Có |
| Seek | Có | Không | Không |
| Next/Previous | Khi phát playlist | Không | Không |
| Metadata | Có | Nếu nguồn cung cấp | Nếu nguồn cung cấp |

Ví dụ thẻ Lovelace:

```yaml
type: media-control
entity: media_player.media_player_vbot_phong_khach
```

Ví dụ điều khiển bằng service:

```yaml
action:
  - service: media_player.media_play_pause
    target:
      entity_id: media_player.media_player_vbot_phong_khach
```

Tua tới giây thứ 90:

```yaml
action:
  - service: media_player.media_seek
    target:
      entity_id: media_player.media_player_vbot_phong_khach
    data:
      seek_position: 90
```

Đặt âm lượng 70%:

```yaml
action:
  - service: media_player.volume_set
    target:
      entity_id: media_player.media_player_vbot_phong_khach
    data:
      volume_level: 0.7
```

Mute loa:

```yaml
action:
  - service: media_player.volume_mute
    target:
      entity_id: media_player.media_player_vbot_phong_khach
    data:
      is_volume_muted: true
```

Phát URL:

```yaml
action:
  - service: media_player.play_media
    target:
      entity_id: media_player.media_player_vbot_phong_khach
    data:
      media_content_type: music
      media_content_id: "https://example.com/audio.mp3"
```

## Media Browser và Media Source

Home Assistant cung cấp Media Source tên **VBot**. Mở:

```text
Media → VBot → <MQTT Client Name>
```

Cấu trúc trên mỗi loa chủ:

```text
VBot_Phong_Khach
├── Nhạc Local
├── Playlist
│   ├── Mặc định
│   └── <các playlist khác>
├── Radio
├── Zing MP3
├── YouTube
├── NhacCuaTui
└── Podcast
```

### Chọn nguồn phát

Thiết bị Host có select **Nguồn Phát Media** với Local / VBot, Bluetooth, AirPlay, Multiroom Audio,
Spotify Connect và DLNA Renderer (khi có phiên). Select gửi JSON `{"action":"select_source","source":"bluetooth"}`
qua `<device>/script/media_control/set` (QoS 1, không retained). Các mã nguồn
khác là `local_media`, `airplay`, `multiroom`, `spotify` và `dlna`.

Lựa chọn hiện tại lấy từ `<device>/media_player/state`, không tự xác nhận thành
công ngay sau khi gửi lệnh. Khi idle hoặc đang phát TTS, select có
thể chưa có lựa chọn tương ứng. Kết quả hoặc lý do thất bại được gửi qua
`<device>/script/media_control/state` và ghi log VBot khi thất bại.

Local cần có bài đã chọn; Bluetooth cần thiết bị đang kết nối; AirPlay cần
phiên phát từ điện thoại. Chuyển AirPlay sang nguồn khác giữ phiên, mute
và disable ALSA; chọn lại AirPlay sẽ enable ALSA và unmute, không gửi pause/play.
Nếu điện thoại tự ngắt phiên, cần phát/kết nối lại từ điện thoại. Nguồn được
chọn được lưu trong bộ nhớ của VBot, không lưu qua khởi động lại.
VBot từ chối chuyển nguồn khi đang giữ audio focus để nói/nghe.

Multiroom cần có phiên âm thanh tại loa. Chọn nguồn này tiếp tục luồng hiện có
tại vị trí live, không tạo phiên mới hoặc đổi nhóm. Chuyển sang nguồn khác chỉ
tạm dừng Multiroom tại loa đang điều khiển, giữ kết nối nhóm.

Loa chủ đang cấp âm thanh qua Audio Bridge không được chuyển nguồn bằng
select WebUI/MQTT. VBot báo: “Hãy dừng phát nhóm hoặc chuyển vai trò loa chủ trước”.
Nếu không đọc được trạng thái vai trò, VBot từ chối chuyển để tránh ngắt âm thanh nhóm.

### Nhạc Local

Thư mục **Nhạc Local** đọc các file âm thanh từ:

```text
/home/pi/VBot_Offline/Media/Music_Local
```

Đường dẫn được giữ là đường dẫn local của VBot, không bị đổi thành URL của
Home Assistant. Tên bài, ảnh bìa và nguồn phát được gửi cùng payload MQTT.

### Playlist

Mỗi playlist hiển thị các bài để phát riêng lẻ. Mục đầu tiên là:

```text
▶ Phát toàn bộ — <tên playlist>
```

Lệnh phát toàn bộ dùng `playlist_id` native của VBot nên tiếp tục hỗ trợ chế
độ tuần tự/ngẫu nhiên/lặp một bài, loop, Next/Previous và đồng bộ trạng thái.

### Tìm kiếm và cache

Zing MP3, YouTube, NhacCuaTui và Podcast có ô tìm kiếm riêng. WebUI ghi kết
quả gần nhất vào cache; khi mở lại thư mục nguồn, Home Assistant hiển thị cache
trước đó mà không cần tìm lại:

| Nguồn | Cache WebUI |
|---|---|
| Zing MP3 | `html/includes/cache/ZingMP3.json` |
| YouTube | `html/includes/cache/Youtube.json` |
| NhacCuaTui | `html/includes/cache/NhacCuaTui.json` |
| Podcast | `html/includes/cache/PodCast.json` |

Zing MP3 được resolve lại URL stream khi phát. YouTube gửi URL video chuẩn cho
bộ resolver sẵn có của VBot, không phụ thuộc PHP/SSH `GetLink_Youtube`. Metadata
từ kết quả tìm kiếm được giữ xuyên suốt nên tên bài không biến thành hash hoặc
basename của URL.

### Chọn VBot làm thiết bị phát

Trong Media Browser, chọn bài rồi chọn entity Media Player của VBot, ví dụ:

```text
Media Player (VBot_Phong_Khach)
```

VBot cũng phát được URL/Media Source khác của Home Assistant nếu loa truy cập
được URL đã resolve. Không dùng `localhost` hoặc `127.0.0.1` làm Home Assistant
internal URL; hãy dùng IP/hostname mà VBot truy cập được.

### API key và đăng nhập WebUI

Đăng nhập WebUI và API Auth là hai lớp riêng:

| Login WebUI | API Auth | Media Browser |
|---|---:|---|
| Tắt | Tắt | Hoạt động không cần key |
| Bật | Tắt | GET media vẫn hoạt động |
| Tắt | Bật | Cần đúng `VBot-API-Key` |
| Bật | Bật | Cần đúng `VBot-API-Key` |

Các GET duyệt/tìm kiếm media tuân theo `api.auth`. Các POST thay đổi playlist
vẫn được bảo vệ bằng đăng nhập/CSRF.

### Media API version và cảnh báo tương thích

Custom kiểm tra nền endpoint:

```text
/includes/php_ajax/Media_Player_Search.php?Media_Source_Health=1
```

Media API v2 quảng bá các capability:

```text
local, playlist, playlist_play_all, radio,
search, cache, youtube_direct
```

Nếu một loa dùng PHP cũ hoặc thiếu capability, Home Assistant ghi cảnh báo
trong log, ví dụ:

```text
VBot_PhongNgu cần cập nhật Media API
```

Khi loa tương thích trở lại, custom không ghi thêm cảnh báo. Loa offline/mất
mạng tạm thời không bị kết luận nhầm là cần cập nhật.
Kết quả kiểm tra cũng có trong Download Diagnostics và System Health.

### Cập nhật PHP Media API trên từng loa

Chép file mới vào đúng từng loa chủ:

```text
/home/pi/VBot_Offline/html/includes/php_ajax/Media_Player_Search.php
```

Sau đó:

```bash
sudo systemctl restart apache2
```

Kiểm tra API Auth tắt:

```bash
curl -sS \
  'http://127.0.0.1/includes/php_ajax/Media_Player_Search.php?Media_Source_Health=1'
```

Nếu API Auth bật:

```bash
read -rsp 'VBot API key: ' VBOT_MEDIA_KEY
curl -sS \
  -H "VBot-API-Key: $VBOT_MEDIA_KEY" \
  'http://127.0.0.1/includes/php_ajax/Media_Player_Search.php?Media_Source_Health=1'
unset VBOT_MEDIA_KEY
```

Mỗi loa chủ phải được cập nhật riêng; cập nhật `VBot_DEV` không tự cập nhật
`VBot_PhongNgu`.

## Cập nhật chương trình và WebUI

Mỗi loa chủ có một thực thể **Cập nhật chương trình VBot** trong `/config/updates`. Thực thể kiểm tra cả `Version.json` và `html/Version.json`. Chỉ WebUI thay đổi cũng hiện cập nhật.

Nút cập nhật và thực thể cùng gửi một lệnh MQTT với đích `both`. VBot tải một gói, cập nhật chương trình trước rồi đến WebUI. Để cập nhật riêng, mở `Update.php` trên loa.

ID chương trình được giữ nguyên. Nếu tự động hóa cũ trỏ tới nút hoặc thực thể cập nhật giao diện riêng, hãy chuyển sang mục chương trình trước khi nâng cấp. Cần phiên bản VBot hỗ trợ lệnh `both`.

Khi thiết bị offline, custom bỏ qua kiểm tra cập nhật để tránh thông báo sai.
Metadata GitHub được cache dùng chung và kiểm tra lại khi thiết bị online trở
lại hoặc người dùng yêu cầu kiểm tra thủ công.

## MQTT availability và đồng bộ trạng thái

Mỗi VBot publish retained availability:

```text
<device>/availability = online | offline
```

Khi nhận `offline` hoặc Home Assistant mất kết nối MQTT, các entity điều khiển
chuyển sang `unavailable`. Việc này ngăn người dùng gửi button/switch command
tới loa không hoạt động. Khi kết nối lại:

1. VBot publish `online`.
2. Home Assistant gửi yêu cầu `state_sync`.
3. VBot publish lại toàn bộ retained state.
4. Entity rời trạng thái `unavailable` sau khi có availability/state hợp lệ.

Khi reload integration, custom xóa trạng thái availability cũ trong bộ nhớ và
chờ retained `online`, tránh hiển thị online giả từ phiên runtime trước.

Nếu availability đã online nhưng entity vẫn unavailable:

- Kiểm tra log `Đã đồng bộ lại toàn bộ trạng thái lên Home Assistant` trên VBot.
- Kiểm tra retained topic bằng MQTT Explorer.
- Kiểm tra broker có ACK và Home Assistant đã subscribe lại sau restart.
- Không publish command với `retain=true`; custom luôn dùng `retain=false`.

## TTS

### Service TTS

Trong Automation UI, chọn trực tiếp một hoặc nhiều thiết bị VBot ở mục tiêu.
Ví dụ YAML dùng target Device của Home Assistant:

```yaml
action: vbot_assistant.say
target:
  device_id:
    - 0123456789abcdef0123456789abcdef
data:
  message: "Xin chào, đây là thông báo từ Home Assistant"
```

Cũng có thể target Media Player entity:

```yaml
action: vbot_assistant.say
target:
  entity_id:
    - media_player.media_player_vbot_phong_khach
    - media_player.media_player_vbot_phong_ngu
data:
  message: "Thông báo phát trên hai loa"
```

Automation cũ dùng `device_id` là MQTT Client Name vẫn được hỗ trợ:

```yaml
action: vbot_assistant.say
data:
  device_id: VBot_Phong_Khach
  message: "Xin chào, đây là thông báo từ Home Assistant"
```

Có thể dùng `text` thay cho `message`:

```yaml
action: vbot_assistant.say
data:
  device_id: VBot_Phong_Ngu
  text: "Đã đến giờ đi ngủ"
```

Ví dụ automation thông báo cửa mở:

```yaml
alias: VBot thông báo cửa mở
trigger:
  - platform: state
    entity_id: binary_sensor.cua_chinh
    to: "on"
action:
  - action: vbot_assistant.say
    data:
      device_id: VBot_Phong_Khach
      message: "Cửa chính đang mở"
mode: single
```

### Text và Button TTS

Nhập nội dung vào:

```text
text.<device>_vbot_tts
```

Sau đó nhấn:

```text
button.<device>_vbot_tts
```

## Conversation Agent

Component tạo một agent VBot cho mỗi config entry. Trong Assist Pipeline, chọn agent tương ứng với loa cần xử lý.

Hai select chế độ xử lý Assist và luồng xử lý khôi phục lựa chọn đã lưu khi
Home Assistant khởi động lại hoặc integration reload. Giá trị hợp lệ là
`chatbot`/`processing` và `api`; dữ liệu cũ không hợp lệ dùng mặc định
`chatbot`/`api`. Lựa chọn được lưu riêng theo thực thể, kể cả khi MQTT làm
trạng thái hiển thị là `unavailable`, để không mất chế độ `processing` đã chọn.
Hai select Assist là cấu hình cục bộ của Home Assistant và vẫn khả dụng khi
MQTT offline; các thực thể điều khiển thiết bị vẫn theo availability của loa.

Hai chế độ:

- `chatbot`: chỉ trả văn bản về Home Assistant, không phát TTS và không chạy LED trên loa.
- `processing`: xử lý lệnh giống luồng chính của VBot, bao gồm điều khiển thiết bị/media; kết quả vẫn trả về Assist.

Chọn chế độ bằng entity:

```text
select.assist_tac_nhan_che_do_xu_ly_<device>
```

Luồng kết nối hiện dùng API:

```text
select.assist_tac_nhan_luong_xu_ly_<device> = api
```

Khi thay URL API bằng Reconfigure, integration tự reload agent.

## Nhóm entity khác

- `number`: âm lượng và độ sáng LED.
- `switch`: microphone, conversation mode, media player, wake-up trong khi phát nhạc, nguồn YouTube/Zing/NhacCuaTui/Radio/Podcast/Local và các tùy chọn VBot khác.
- `select`: kiểu hiển thị log và chế độ Agent.
- `sensor`: phiên bản/ngày phát hành chương trình và giao diện.
- `button`: media, volume, playlist, báo chí, TTS, xử lý câu lệnh và nguồn hệ thống.
- `text`: nội dung TTS, câu lệnh xử lý, tên báo và URL nhạc.

## MQTT topics chính

```text
<device>/media_player/state
<device>/availability
<device>/tts/state
<device>/script/media_control/set
<device>/script/playlist_control/set
<device>/script/volume_control/set
<device>/script/vbot_tts/set
<device>/script/main_processing/set
<device>/number/volume/set
<device>/number/led_brightness/set
```

Topic trạng thái dùng retained message. Topic lệnh của component luôn dùng `retain=false` để không chạy lại lệnh cũ khi VBot kết nối lại.

`<device>/tts/state` lần lượt trả về `generating`, `playing`, `finished` hoặc
`error`. Media Player cũng cung cấp các thuộc tính `playlist_active`,
`playlist_index`, `playlist_total` và `playlist_loop`.

## Xử lý sự cố

Sau khi nâng cấp component, hãy khởi động lại Home Assistant. Nếu entity cũ
không nhận capability mới (seek/mute/next/previous), vào **Cài đặt → Thiết bị
& dịch vụ → Thực thể**, kiểm tra entity bị vô hiệu hóa hoặc xóa entity cũ rồi
để integration tạo lại.

### Entity Media Player unavailable

- Kiểm tra MQTT Broker và MQTT Client Name.
- Kiểm tra VBot đã bật MQTT.
- Kiểm tra topic `<device>/media_player/state` bằng MQTT Explorer.

### TTS không phát

- Kiểm tra `device_id` đúng MQTT Client Name.
- Kiểm tra topic `<device>/script/vbot_tts/set`.
- Kiểm tra TTS engine đang được bật trong VBot.
- Kiểm tra `sensor.trang_thai_tts_<device>`; trạng thái `error` có thuộc tính
  `error` mô tả nguyên nhân.

### Agent không phản hồi

- Mở URL API VBot từ máy Home Assistant.
- Kiểm tra port API, firewall và URL trong Reconfigure.
- Chọn luồng `api` và chế độ `chatbot` hoặc `processing`.

### Báo trùng MQTT Client ID

Từ `1.8.31`, MQTT Client ID được kiểm tra không phân biệt chữ hoa/chữ thường.
Ví dụ `VBot_LivingRoom` và `vbot_livingroom` được xem là cùng một ID để tránh
trùng `unique_id` của entity. Home Assistant sẽ chặn entry mới và tạo thông báo
chỉ rõ thiết bị đã cấu hình đang xung đột; hãy đổi Client ID trên một thiết bị.

### Repairs và binary sensor

Phiên bản `1.9.0` đưa các lỗi cần người dùng xử lý vào mục **Sửa chữa** của Home
Assistant: Client ID trùng, API key bị từ chối và Media API WebUI quá cũ. Component
cũng cung cấp binary sensor chuẩn cho MQTT, microphone và Bluetooth. Các binary
sensor này mặc định tắt; bật chúng trong trang thiết bị nếu cần automation.

Backend VBot cùng phiên bản contract sẽ quảng bá capability qua mDNS và MQTT,
gửi trạng thái OTA tại
`<client_id>/update/state`, và hỗ trợ tùy chọn backup của Update Entity.

Media state giữ chu kỳ 1 giây. Playlist state tối đa mỗi 2 giây; Multiroom cập
nhật mỗi 1 giây khi hoạt động và mỗi 5 giây khi rảnh; host sensor tối đa mỗi
5 giây. Danh sách nhóm Multiroom được cache 10 giây. Playlist manifest được
cache một bản trong RAM và chỉ đọc lại khi file đổi
`mtime`. Cache không chứa nhạc hoặc ảnh bìa và không tích lũy phiên bản cũ.

### Media Browser yêu cầu đăng nhập WebUI

- Xác nhận đúng loa trong thông báo/log; Media Browser toàn cục có thể liệt kê
  nhiều VBot với phiên bản PHP khác nhau.
- Cập nhật `Media_Player_Search.php` trên chính loa báo lỗi và restart Apache.
- Nếu `api.auth.active=true`, Reconfigure Config Entry bằng đúng API key.
- Thử endpoint `Media_Source_Health=1` bằng `curl` như hướng dẫn ở trên.

### Playlist báo “Không có mục nào”

- Kiểm tra `Playlist_Manager=1` có trả `success=true` và mảng `playlists`.
- Custom từ `1.8.29` không còn che lỗi đăng nhập/PHP cũ thành thư mục rỗng.
- Kiểm tra file `html/includes/cache/PlayLists.json` và thư mục
  `html/includes/cache/playlists/` trên đúng loa.

### Tìm kiếm báo `[object Object]`

Nâng cấp custom từ `1.8.25` trở lên. Lỗi provider được chuyển thành văn bản và
ghi vào log `custom_components.vbot_assistant.media_source`. Với YouTube, kiểm
tra YouTube Data API v3, quota và giới hạn của Google API key.

### Tên bài hát hiển thị hash hoặc tên file

Nâng cấp custom `1.8.26` trở lên và cập nhật `Api.py`, `Api_MQTT.py` tương ứng
trên VBot. Các bản mới giữ title/artist/cover/source từ Media Browser qua MQTT.

### Cache nguồn trực tuyến không hiển thị

- Tìm kiếm ít nhất một lần để WebUI tạo/cập nhật cache.
- Kiểm tra quyền đọc các file cache Zing/YouTube/NhacCuaTui/Podcast.
- Kiểm tra log Media Source; lỗi xác thực không còn được coi là cache rỗng.

### Next/Previous không hoạt động

Hai nút chỉ hoạt động khi VBot đang phát playlist. Chúng không điều khiển danh sách phát trên điện thoại qua AirPlay/Bluetooth.

### Không tua được

Seek chỉ hỗ trợ Media Player nội bộ. Home Assistant gửi giây; component tự chuyển sang mili-giây cho VLC. WebUI VBot vẫn giữ định dạng mili-giây cũ.

## Liên kết

- VBot Offline: https://github.com/marion001/VBot_Offline
- Hỗ trợ: https://www.facebook.com/groups/1148385343358824

## Cập nhật 1.10.1

- mDNS cập nhật tên, phiên bản, capability và lần nhận ngay cả khi URL không đổi; chỉ xác minh API khi tự đổi URL. Metadata đơn thuần không reload integration.
- Capability MQTT là snapshot thay thế mDNS; Media API quyết định các capability media đã biết. Snapshot rỗng hợp lệ loại bỏ capability cũ. Lỗi kết nối Media API tạm thời giữ snapshot cuối.
- Duration/position là giây; chỉ field `_ms` được chia 1000. Hỗ trợ audio dài trên 10000 giây.
- Select nguồn phát nhận kết quả qua `<device>/script/media_control/state`: thất bại ghi log HA và thuộc tính `last_source_error`, `failed_source`; lựa chọn vẫn chỉ đổi theo snapshot thực tế.
- Trong **Cấu hình/Tùy chọn integration**, `assist_timeout` cho phép 15–180 giây, mặc định 120. Timeout kết nối HTTP 5 giây. Không tự gửi lại lệnh khi timeout.
- Khi phát hành, commit cả `tests` và `.github/workflows/validate.yml` để CI chạy trên GitHub.

<img width="513" height="1021" alt="Image" src="https://github.com/user-attachments/assets/1a5f0020-d08a-4903-9aa8-11587ec6742c" />

## 1.19.0

Cập nhật chương trình VBot hiển thị phần trăm khi thiết bị gửi tiến trình, giai đoạn và trạng thái khôi phục nếu có. Cảm biến MQTT bổ sung cho máy chủ gồm nhiệt độ CPU, RAM, thời gian chạy, bộ thu mic, kết nối USB, phiên bản và số lần ngắt One Hub. Với VBot cũ, cảm biến chưa có dữ liệu có thể hiện unknown. Không cần đổi ID thiết bị.

