# ERBeasy — 跨校課程與志願報名管理系統

**ERBeasy** 是一個基於 **Django**、**PostgreSQL** 與 **HTMX** 開發的跨校課程報名與智能學額分配平台。系統支援訪客免預先註冊直接報名、入息審查自動計費、線上入學測試、條件式付款閘道及自動開戶發信；在後端則結合 **Django Signals**、**Admin 人工審批把關**與 **Cron Job 定時排程**，實現嚴謹的名額遴選、雙向錄取確認、提早成班判定及候補遞補機制。

---

## 技術棧 (Tech Stack)

* **後端核心框架**：Python 3.14.x + **Django 5.2**
* **模板、樣式與動態交互**：Django Template Engine (DTL) + **Bootstrap 5** + `django-widget-tweaks` + **HTMX**（搭配 `django-htmx` 處理側邊欄局部載入、課程類別連動下拉選單、願望清單收藏及即時狀態切換，無重型前端框架）
* **關聯式資料庫與驅動**：**PostgreSQL** + `psycopg2`
* **資訊安全與敏感資料加密**：**`cryptography` (Fernet 對稱加密)** 搭配 SHA-256 雜湊索引，實現學生 `HKID` 的資料庫欄位級別加密（Field-Level Encryption）與快速查重
* **金流整合 (Payment Gateway)**：第三方付款閘道（如 Stripe / 模擬金流介面，支援線上付款與失敗後重新補繳機制）
* **事件驅動與排程引擎**：
  * **Django Signals**：即時處理達標狀態切換、錄取名單遴選、提早開班判定及候補遞補連鎖反應
  * **Django Custom Admin Actions**：支援管理員批量審批開班，以及在拒絕／變更狀態時透過中間表單強制記錄原因日誌
  * **Linux Cron Job + Django Management Command**：每日 `00:00` 定時掃描逾期確認、截止班別及已結課班別
* **郵件與開發輔助工具**：Django SMTP Email Backend（自動開戶臨時密碼與通知發信）、`python-dotenv`（環境變數管理）、`Pillow`（圖片處理）及 `django-debug-toolbar`（SQL 效能調優）


---

## 專案目錄結構 (Folder Structure)

```text
erbeasy/
├── config/                         # Django 專案核心設定 (startproject)
│   ├── __init__.py
│   ├── settings.py                 # PostgreSQL、SMTP、Payment Gateway 及註冊所有 Apps
│   ├── urls.py                     # 總路由分發 (include 各 App 的 urls.py)
│   └── wsgi.py / asgi.py
│
├── accounts/                       # App 1: 帳號認證與共用設定 (startapp accounts)
│   ├── migrations/
│   ├── admin.py                    # 註冊自訂 User 模型
│   ├── forms.py                    # 登入、註冊、修改個人資料、入息級別與重設密碼表單
│   ├── models.py                   # 自訂 User 模型 (含角色、入息級別、強制改密標記與 saved_classes)
│   ├── urls.py                     # 登入、登出、註冊、Profile Settings 路由
│   └── views.py                    # 帳號認證、首次登入強制改密及個人資料設定視圖
│
├── student/                        # App 2: 學生端報名漏斗與招生引擎 (startapp student)
│   ├── management/
│   │   └── commands/
│   │       └── check_expirations.py # 每日 00:00 Cron Job 執行的逾期與結課檢查指令
│   ├── migrations/
│   ├── admin.py                    # 註冊 Registration, Notification
│   ├── apps.py                     # 註冊 Signals (ready 方法)
│   ├── forms.py                    # 訪客/會員個人資料與入息申報表
│   ├── models.py                   # Registration (報名、測試與付款紀錄), Notification (站內通知)
│   ├── signals.py                  # 達標轉待批、Admin 核准後發信、提早開班、一退一補連鎖反應邏輯
│   ├── urls.py                     # 多步驟報名表單、模擬測試、付款回調、Dashboard、Accept/Decline 路由
│   └── views.py                    # 報名漏斗視圖、自動開戶邏輯、學生主控台及 HTMX 局部切換視圖
│
├── school/                         # App 3: 學校資料與校方管理 (startapp school)
│   ├── migrations/
│   ├── admin.py                    # 註冊 School 模型
│   ├── forms.py                    # 學校代表提交／修改開班申請表單
│   ├── models.py                   # School 模型
│   ├── urls.py                     # 學校總覽/詳情頁、校方 Dashboard、開班管理與名單路由
│   └── views.py                    # 公開學校介紹、校方開班管理（含查看 Admin 拒絕/變更原因）視圖
│
├── courses/                        # App 4: 課程大綱與開辦班別 (startapp courses)
│   ├── migrations/
│   ├── admin.py                    # 註冊 Course, Class (含批量批准發信及填寫拒絕/變更原因之 Admin Actions)
│   ├── models.py                   # Course (含標準學費), Class (含 8 階段狀態與 admin_remarks 原因日誌)
│   ├── urls.py                     # 課程與班別總覽、課程詳情頁路由
│   └── views.py                    # 公開課程目錄、多條件篩選與跨校班別比較視圖
│
├── pages/                          # App 5: 首頁、最新消息與公開指南 (startapp pages)
│   ├── migrations/
│   ├── admin.py                    # 註冊 Announcement 模型
│   ├── forms.py                    # 聯絡我們與學校加盟表單 (提交直接觸發 Email)
│   ├── models.py                   # Announcement 模型
│   ├── urls.py                     # 首頁、最新消息、FAQ 報名指南、聯絡表單路由
│   └── views.py                    # 首頁、公告瀏覽及聯絡寄信視圖
│
├── templates/                      # 全站共用與分層模板目錄 (DTL + HTMX)
│   ├── base.html                   # 全站母版 (導覽列、頁尾、引入 HTMX)
│   ├── admin/                      # 自訂 Admin Action 中間確認表單模板 (輸入拒絕/變更原因)
│   ├── accounts/                   # 登入、註冊、首次改密、個人資料設定
│   ├── student/                    # 報名表單、模擬入學測試頁、成功提示 Modal、學生 Dashboard、歷史紀錄
│   ├── school/                     # 學校總覽與詳情頁、學校代表 Dashboard、開班表單
│   ├── courses/                    # 課程總覽與課程詳情頁
│   ├── pages/                      # 首頁、最新消息、FAQ 指南、聯絡我們
│   └── partials/                   # HTMX 局部更新片段 (側邊欄內容、通知列表、收藏按鈕)
│
├── static/                         # 靜態資源 (原生 CSS, 圖片)
├── .env.example                    # 環境變數範本 (PostgreSQL, Secret Key, SMTP, Payment Keys)
├── manage.py
├── requirements.txt                # Python 依賴套件清單 (含 psycopg[binary])
└── README.md
```

---

## 全站頁面與功能架構

### 1. 公開資訊與行銷區（所有訪客）
* **首頁與最新消息頁 (Index & News)**：展示最新招生通告、重要日期及精選課程入口。
* **課程與班別總覽頁 (Course & Class Catalog)**：瀏覽所有基礎課程及各校開辦的班別，支援按學科領域與修讀模式（全日制 / 半日制）篩選，並可直接點擊「立即報名 (Apply)」。
* **課程詳情頁 (Course Detail)**：查看單一課程大綱、標準學費、修讀時數，並跨校比較所有開辦該課程的班別時間與地點。
* **合作學校總覽與詳情頁 (Schools Directory & Detail)**：瀏覽所有合作學校名單，並進入單一學校頁面查看其背景、聯絡方式及旗下招生班別。
* **報名指南與常見問題 (How It Works & FAQ)**：視覺化說明入息減免規則、入學測試、雙志願排隊及候補遞補機制。
* **聯絡我們與學校加盟 (Contact & Partner With Us)**：提供一般查詢及新學校申請加入 ERBeasy 的聯絡表單（提交後直接觸發系統電郵通知管理員）。

### 2. 用戶工作區（透過 HTMX 側邊欄與局部元件流暢切換）
* **學生 (Student)**：
  * **多步驟報名漏斗 (Apply Funnel)**：支援未登入訪客與已登入會員直接點擊報名，依序完成「個人資料與入息申報 ➔ 線上入學測試（模擬頁） ➔ 條件式付款 ➔ 成功提示視窗」。
  * **個人主控台 (Dashboard)**：
    * **進行中志願追蹤**：顯示第 1、第 2 志願的個人狀態（`PENDING` 排隊中 / `OFFERED` 待確認）以及**所選班別的即時開班進度**；支援在 `PENDING` 階段主動退出，或於限期 (`offer_expires_at`) 內 **接受 (Accept)** / **拒絕 (Decline)**。
    * **已正式入讀課程 (Current Enrolled Courses)**：展示所有已確認入讀 (`ACCEPTED`) 的課程詳情、開課日期、地點及班別最新狀態。
  * **我的收藏 / 願望清單 (Saved Classes / Wishlist)**：透過 HTMX 一鍵收藏感興趣的班別，方便日後報名比較。
  * **站內通知中心 (In-App Notifications)**：即時接收預留學額、候補遞補成功及開班確認通知。
  * **歷史報名紀錄 (History)**：查閱過往已修畢、已取消、曾退出或被拒絕的申請紀錄。
  * **個人資料設定 (Profile Settings)**：更新個人基本資料、入息級別及修改登入密碼。
* **學校代表 (School Representative)**：
  * **開班數據概覽 (Analytics Summary)**：查看該校總開班數、總確認收生人數及平均滿座率。
  * **開班申請與管理 (Class Management)**：基於現有 `Course` 提交開班申請；在管理員審批前 (`PENDING_APPROVAL`) 可修改班別細節或撤回申請；若申請被拒或狀態被管理員變更，可於列表查看 `admin_remarks` 原因說明。
  * **個人資料設定 (Profile Settings)**：管理代表帳號資料與密碼。
* **系統管理員 (Django Admin)**：
  * 管理基礎課程 (`Course`)、學校 (`School`)、發佈最新消息 (`Announcement`)。
  * **雙重人工審批把關與日誌紀錄**：透過篩選器與 Custom Admin Actions 批量審批新開班申請、批准已達標班別 (`READY_FOR_CONFIRMATION`) 開始發送確認電郵；當拒絕開班或手動變更班別狀態時，必須於中間表單填寫原因 (`admin_remarks`) 並同步寫入系統操作日誌。

---

## 核心業務邏輯與自動化架構

### 1. 智慧報名漏斗、自動開戶與測試中心 (Registration Funnel, Auto-Onboarding & Test Hub)
1. **個人資料申報與自動開戶**：無論是否已登入，用戶點擊班別「Apply」後填寫個人資料（含 HKID、電郵）、挑選第一／第二志願（第二志願可留空），並申報薪金級別 (`salary_range`)。系統核對歷史黑名單並計算應繳學費 (`course_fee` / `course_subsidize_fee`)，隨即寫入報名紀錄並完成帳號綁定：
   * **自動帳號核對**：未註冊訪客自動建立 `STUDENT` 帳號與 `Student` 檔案，並寄發含**臨時密碼**（`must_change_password = True`）之確認信；已註冊會員則直接綁定現有帳號。
   * **初始狀態判定**：需參加測驗的志願設為 `test_status = PENDING_TEST`、`status = PENDING_TEST`；獲豁免測驗的志願設為 `test_status = N/A`、`status = PENDING`（直接進入排隊隊列）。
2. **測試中心與個別入學測驗 (Test Hub & Admission Test)**：
   * 提交報名表後，系統導向專屬 **測試中心頁面 (Test Hub)**，列出第 1 與第 2 志願讓學生逐一進行線上測驗（現階段採用模擬靜態頁，透過 `test_status` 欄位解耦題庫擴充）。
   * **中途取消與補考機制**：若學生在 Test Hub 點擊取消或暫時離開，日後登入學生主控台 (Dashboard) 時，對應的 `PENDING_TEST` 紀錄仍會顯示 **「進行測試 (Take Test)」** 按鈕供隨時補考。
   * **測驗結果判定**：未通過者標記 `test_status = FAILED`、`status = TEST_FAILED`，永久限制再次報名該班別；通過者標記 `test_status = PASSED`、`status = PENDING`，正式進入排隊隊列並導回學生主控台。
3. **達標發信與「繳費並確認 (Pay & Confirm)」合併機制**：
   * 學生無需在未成班前預先繳費。當班別報名人數達標（`PENDING >= min_students`）並獲校方／管理員核准發信後，系統將錄取學生的狀態設為 **`OFFERED`**。
   * 學生於主控台見到 **`OFFERED`** 紀錄時，點擊 **「繳費並確認 (Pay & Confirm)」** 按鈕：
     * **需繳費學員 (`course_fee > 0`)**：導向該班別的結算與 Payment Gateway 頁面，完成線上付款後系統自動更新付款紀錄並將狀態確認為 **`ACCEPTED`**。
     * **全額豁免學員 (`course_fee == 0`)**：畫面上彈出 **二次確認視窗 (Double Confirmation Modal)**，點擊確認後直接設為 **`ACCEPTED`**，並自動取消其另一個志願。


### 2. 志願排隊防呆與互斥限制
* **雙志願鎖定與重置 (Application Lock & Reset)**：若學生僅退出其中一個志願，系統不會開放重新報名；必須**兩個志願皆已退出（或全數結束）**時，方允許重新提交新的報名申請。
* **歷史退選／拒絕限制 (Re-registration Restriction)**：任何曾對特定班別執行過主動退出 (`DROPPED`) 或拒絕確認 (`DECLINED`) 的學生，系統將永久限制其再次報名該同一班別。
* **互斥錄取連動**：當學生正式接受（`ACCEPTED`）其中一個志願後，系統會自動取消其另一個志願，並即時釋出該名額予其他候補者。

### 3. 班別生命週期狀態 (`Class.status` 8 大階段)
1. `PENDING_APPROVAL`：**待管理員審批開班**（校方剛提交，尚未公開招生）
2. `RECRUITING`：**招生中（等待達到最低人數）**（已獲批公開報名，尚未達 `min_students`）
3. `READY_FOR_CONFIRMATION`：**人數已達標（待 ERB 管理員批准發信）**（報名人數已達 `min_students`，等待管理員在 Admin 後台核准）
4. `SENDING_CONFIRMATIONS`：**發送確認通知中**（已獲管理員核准，系統正按志願與時間順序發送 `OFFERED` 確認信）
5. `OPEN_AVAILABLE`：**已確定開班（仍有剩餘學額）**（確認人數已達 `min_students` 確定成班，但未滿 `class_size`，持續招收與遞補中）
6. `OPEN_FULL`：**已確定開班（名額已滿）**（確認人數已達 `class_size` 上限，停止招收與遞補）
7. `CANCELLED`：**已取消／未能成班**（管理員拒絕並填寫原因，或過期且候補耗盡後仍未達 `min_students`）
8. `COMPLETED`：**已結課**（課程已過 `end_date` 圓滿結束）

### 4. 自動化招生引擎（Django Signals ＋ Admin 人工核准 ＋ Cron Job 協作）
1. **達標自動轉待批 (`PENDING >= min_students`)**：當某班別的有效報名人數達到 `min_students` 時，Django Signal 自動將狀態由 `RECRUITING` 更新為 **`READY_FOR_CONFIRMATION`**（**暫不寄信**，等待管理員核實）。
2. **Admin 核准與日誌把關**：
   * ERB 管理員於後台篩選 `READY_FOR_CONFIRMATION` 班別，勾選並執行 Custom Admin Action **「批准發送錄取確認信」**，將狀態更新為 **`SENDING_CONFIRMATIONS`**。
   * 若管理員拒絕開班或手動變更狀態，則透過中間表單填寫原因並儲存至 `admin_remarks` 與系統日誌。
3. **Signal 啟動遴選與「一退一補」連鎖反應**：
   * 狀態一轉為 `SENDING_CONFIRMATIONS`，Signal 立即按 **`choice`（第 1 志願優先）➔ `created_at`（報名時間先後）** 排序，挑選最多 `class_size` 名學生設為 `OFFERED`、設定 `offer_expires_at`，並發送確認電郵與站內通知。
   * **提早確認開班 (Early Open)**：一旦 `ACCEPTED` 人數達到 `min_students`，系統立即將狀態更新為 **`OPEN_AVAILABLE`**。
   * **持續候補遞補**：即使已轉為 `OPEN_AVAILABLE`，只要有學生 `DECLINED`、`DROPPED` 或超時失效，系統仍自動遞補下一位 `PENDING` 學生，直至 `ACCEPTED == class_size`（轉為 **`OPEN_FULL`**）或候補名單耗盡。
4. **每日定時排程 (`Cron Job` 每日 00:00 執行)**：
   * 執行 `python manage.py check_expirations`：處理超時未回覆的 `OFFERED`（轉為 `DECLINED` 觸發遞補）、過期未達標的班別（轉為 `CANCELLED`）及已過 `end_date` 的開班（轉為 `COMPLETED`）。

---
## 資料庫設計與系統狀態圖 (Database Schema & UML Diagrams)

### 1. 實體關聯圖 (Entity Relationship Diagram)

```mermaid
erDiagram
    SCHOOL ||--o{ USER : "employs"
    USER ||--o| STUDENT : "has profile"
    SCHOOL ||--o{ COURSE_CLASS : "offers"
    COURSE ||--o{ COURSE_CLASS : "defines"
    USER ||--o{ REGISTRATION : "submits"
    COURSE_CLASS ||--o{ REGISTRATION : "receives"
    USER }o--o{ COURSE_CLASS : "saves to wishlist"
    USER ||--o{ ANNOUNCEMENT : "publishes"
    USER ||--o{ NOTIFICATION : "receives"

    SCHOOL {
        string school_code PK "max_length=4, uppercase, e.g. HKCT"
        string school_name UK "max_length=200, unique"
        string phone_no "max_length=20"
        string school_address "max_length=255"
        boolean is_active "default=True"
    }

    USER {
        int id PK
        string email UK "max_length=254, unique, login username"
        string password "max_length=128, hashed"
        string user_type "max_length=20, choices: ERB_ADMIN/SCHOOL_ADMIN/STUDENT"
        string user_name "max_length=150"
        string user_post "max_length=100, nullable"
        string contact_no "max_length=20"
        boolean must_change_password "default=False"
        string school_code FK "max_length=4, nullable, on_delete=CASCADE"
    }

    STUDENT {
        int id PK
        string student_no UK "max_length=20, unique, nullable, e.g. CTJD069EG006001"
        int user_id FK "OneToOne -> User, on_delete=CASCADE"
        string english_name "max_length=150"
        string chinese_name "max_length=50, nullable"
        string hkid "max_length=255, encrypted at field-level"
        string hkid_hash UK "max_length=64, SHA-256 unique index for lookup"
        string sex "max_length=10, choices: M/F"
        string mobile "max_length=20"
        string residential_address "max_length=255"
        string corresponding_address "max_length=255, nullable"
        string employment_status "max_length=30, choices: SELF_EMPLOYED/PART_TIME/FULL_TIME/UNEMPLOYED_NON_ENGAGED"
        string salary_range "max_length=20, choices: LOW/MIDDLE/HIGH"
    }

    COURSE {
        string course_code PK "max_length=10, uppercase, e.g. ERP101"
        string course_name "max_length=200"
        text course_description "not null"
        decimal no_of_hours "max_digits=5, decimal_places=1"
        string category "max_length=100, field of study"
        string course_type "max_length=100"
        string study_mode "max_length=20, choices: FULL_TIME/HALF_TIME"
        decimal course_fee "max_digits=8, decimal_places=2, default=0.00"
        decimal course_subsidize_fee "max_digits=8, decimal_places=2, default=0.00"
        boolean test_needed "default=True"
        date course_effective_date "not null"
        date course_expiry_date "nullable"
    }

    COURSE_CLASS {
        int id PK
        string class_code UK "max_length=12, unique, nullable before approval"
        string class_name "max_length=200"
        string course_code FK "max_length=10, on_delete=PROTECT"
        string school_code FK "max_length=4, on_delete=PROTECT"
        string teacher "max_length=100"
        int min_students "positive int, min=1"
        int max_students "positive int, >= min_students"
        date class_start_date "not null"
        date class_end_date "not null"
        date reg_expiry_date "not null"
        string venue "max_length=255"
        string class_status "max_length=30, 8 stages"
        text admin_remarks "nullable, reason log"
    }

    REGISTRATION {
        int id PK
        string registration_no UK "max_length=25, unique"
        int user_id FK "nullable, on_delete=CASCADE"
        int course_class_id FK "on_delete=PROTECT"
        int choice "choices: 1 or 2"
        string email "max_length=254"
        string hkid "max_length=255, encrypted at field-level"
        string hkid_hash "max_length=64, SHA-256 index for blacklist lookup"
        string class_student_no "max_length=20, nullable, assigned when enrolled"
        string test_status "max_length=20, choices: N/A/PENDING_TEST/PASSED/FAILED"
        decimal course_fee "max_digits=8, decimal_places=2"
        decimal pay_amount "max_digits=8, decimal_places=2, default=0.00"
        string pay_by "max_length=50, nullable"
        datetime payment_date "nullable"
        string payment_status "max_length=20, NOT_REQUIRED/UNPAID/FAILED/PAID"
        datetime registration_date "auto_now_add=True"
        datetime class_offered_at "nullable"
        datetime offer_expires_at "nullable"
        string status "max_length=20, default=PENDING_TEST, 8 statuses"
        text dropped_reason "nullable"
    }

    ANNOUNCEMENT {
        int id PK
        string title "max_length=200"
        text content "not null"
        datetime published_at "auto_now_add=True"
        boolean is_active "default=True"
        int author_id FK "on_delete=SET_NULL, nullable"
    }

    NOTIFICATION {
        int id PK
        int recipient_id FK "on_delete=CASCADE"
        string message "max_length=255"
        boolean is_read "default=False"
        datetime created_at "auto_now_add=True"
    }
```


### 2. 班別生命週期狀態機圖 (Class Lifecycle State Diagram)

```mermaid
stateDiagram-v2
    [*] --> PENDING_APPROVAL : 學校代表提交開班
    PENDING_APPROVAL --> RECRUITING : ERB Admin 批准公開招生 (生成 12 碼 class_code)
    PENDING_APPROVAL --> CANCELLED : ERB Admin 拒絕 (填寫 admin remarks)

    RECRUITING --> READY_FOR_CONFIRMATION : Signal 偵測報名 >= min_students (通知校方)
    RECRUITING --> CANCELLED : 過期 (reg_expiry_date) 未達標

    READY_FOR_CONFIRMATION --> SENDING_CONFIRMATIONS : School Admin 於校方主控台核准發信
    READY_FOR_CONFIRMATION --> CANCELLED : School Admin 決定取消 (填寫原因)

    SENDING_CONFIRMATIONS --> OPEN_AVAILABLE : 確認人數 >= min_students (提早成班)
    SENDING_CONFIRMATIONS --> CANCELLED : 候補耗盡且確認 < min_students

    OPEN_AVAILABLE --> OPEN_FULL : 確認人數 == class_size (額滿停止遞補)
    OPEN_AVAILABLE --> COMPLETED : 過了 class_end_date 圓滿結課
    OPEN_FULL --> COMPLETED : 過了 class_end_date 圓滿結課

    CANCELLED --> [*]
    COMPLETED --> [*]
```
### 3. 系統用例圖 (UML Use Case Diagram)

```mermaid
flowchart LR
    %% 角色定義 (Actors)
    Guest(["訪客 / 學生<br/>(Guest / Student)"])
    SchoolRep(["學校代表<br/>(School Rep)"])
    Admin(["系統管理員<br/>(ERB Admin)"])
    Cron(["定時排程<br/>(Cron Job 00:00)"])

    subgraph ERBeasy ["ERBeasy 跨校課程與志願報名系統"]
        UC1("瀏覽首頁消息、課程與學校詳情")
        UC2("收藏感興趣的班別 (HTMX Wishlist)")
        UC3("填寫報名表、申報入息與線上測試")
        UC4("條件式線上繳費 (Payment Gateway)")
        UC5("追蹤志願進度、退出或 Accept/Decline 學額")
        UC6("管理個人資料與修改密碼")

        UC7("提交／編輯待審批開班申請")
        UC8("查看開班數據概覽與確認學生名單")

        UC9("管理基礎課程、學校與發佈最新消息")
        UC10("審批開班申請與核准達標班別發信")
        UC11("拒絕／變更班別狀態並記錄原因日誌")

        UC12("掃描逾期確認、截止與結課班別")
    end

    %% 關聯連線
    Guest --> UC1
    Guest --> UC2
    Guest --> UC3
    UC3 -.->|需繳費時觸發| UC4
    Guest --> UC5
    Guest --> UC6

    SchoolRep --> UC7
    SchoolRep --> UC8
    SchoolRep --> UC6

    Admin --> UC9
    Admin --> UC10
    Admin --> UC11

    Cron --> UC12
```

### 4. 報名漏斗、Admin 核准與「一退一補」循序圖 (UML Sequence Diagram)

```mermaid
sequenceDiagram
    autonumber
    actor S as 學生 / 訪客 (Student)
    participant Web as Django Views & DTL
    participant DB as PostgreSQL
    participant Sig as Django Signals
    actor Sch as 學校管理員 (School Admin)
    participant Mail as Email & Notification

    %% 階段一：填表、自動開戶與進入 Test Hub
    S->>Web: 點擊 Apply、挑選志願(第2志願可留空)、填寫個人資料(含 HKID)與薪金級別
    Web->>DB: 檢查 HKID / Email 是否有 TEST_FAILED、DROPPED 或 DECLINED 紀錄
    Web->>Web: 計算學費 (course_fee / course_subsidize_fee)
    alt 訪客電郵尚未註冊
        Web->>DB: 自動建立 User & Student 檔案 (產生臨時密碼)
        Web->>Mail: 寄出「帳號建立與報名確認信 ＋ 臨時密碼」
    else 現有會員
        Web->>Mail: 寄出「報名受理確認信」
    end
    Web->>DB: 建立 1 至 2 筆 Registration (需測試則 status=PENDING_TEST；豁免則 N/A 並直接 PENDING)
    Web-->>S: 導向測試中心頁面 (Test Hub)

    %% 階段二：Test Hub 逐一測驗 (支援取消後回 Dashboard 補考)
    alt 學生在 Test Hub 點擊取消 (Cancel)
        S->>Web: 點擊取消 / 稍後再考
        Web-->>S: 導向登入 / 學生主控台 (Dashboard 保留 Take Test 按鈕)
    else 學生選擇志願進行線上入學測試
        S->>Web: 提交模擬入學測試 (Dummy Test)
        alt 測試未通過 (FAILED)
            Web->>DB: 更新 test_status=FAILED, status=TEST_FAILED (永久禁止再報該班)
            Web-->>S: 顯示未通過提示並返回 Test Hub / Dashboard
        else 測試通過 (PASSED)
            Web->>DB: 更新 test_status=PASSED, status=PENDING (正式進入排隊隊列)
            Web-->>S: 導回學生主控台 (Dashboard)
        end
    end

    %% 階段三：達標通知校方與核准發信
    DB->>Sig: 觸發 Registration post_save (僅限 status=PENDING)
    Sig->>DB: 檢查班別 PENDING 人數是否 >= min_students
    alt 人數達標
        Sig->>DB: 更新 Class.status = READY_FOR_CONFIRMATION
        Sig->>Mail: 通知 School Admin 該班別已達開班門檻，請登入核准
    end

    Sch->>Web: 於學校主控台核實並點擊「批准發送確認信」
    Web->>DB: 更新 Class.status = SENDING_CONFIRMATIONS
    DB->>Sig: 觸發 Class post_save
    Sig->>DB: 按 choice(1優先) -> registration_date 選出最多 max_students 人設為 OFFERED
    Sig->>Mail: 發送「預留學額確認信」與站內通知給學生

    %% 階段四：學生 Pay & Confirm、提早成班與一退一補
    alt 學生 A 點擊 Pay & Confirm 接受學額
        S->>Web: 於 Dashboard 點擊 Pay & Confirm
        alt 需繳費 (course_fee > 0)
            Web-->>S: 導向該班別 Payment Gateway 付款頁
            S->>Web: 完成線上付款
            Web->>DB: 記錄 payment_status=PAID，自動更新狀態為 ACCEPTED 並取消另一志願 (DROPPED)
        else 全額豁免 (course_fee == 0)
            Web-->>S: 顯示二次確認視窗 (Double Confirmation Modal)
            S->>Web: 確認接受學額
            Web->>DB: 更新狀態為 ACCEPTED 並自動取消另一志願 (DROPPED)
        end
        DB->>Sig: 觸發 Registration post_save
        opt 若 ACCEPTED 人數 >= min_students
            Sig->>DB: 提早更新 Class.status = OPEN_AVAILABLE
        end
        opt 若 ACCEPTED 人數 == max_students
            Sig->>DB: 更新 Class.status = OPEN_FULL (停止遞補)
        end
    else 學生 B 拒絕學額 (Decline) 或 Cron 掃描超時
        S->>Web: 點擊 Decline (或 Cron 00:00 標記超時 DECLINED)
        Web->>DB: 更新狀態為 DECLINED
        DB->>Sig: 觸發 Registration post_save (一退一補)
        Sig->>DB: 撈取下一位 PENDING 候補者 (按 choice -> registration_date) 設為 OFFERED
        Sig->>Mail: 發送候補遞補確認信與站內通知
    end
```
### 5. 用戶瀏覽與操作流程圖 (End-to-End User Flow Chart)

```mermaid
flowchart TD
    Start(["用戶開啟瀏覽器進入首頁 Index Page"]) --> Browse{"瀏覽或搜尋公開資訊"}

    Browse -->|查看公告| News["最新消息頁 News"]
    Browse -->|查詢合作機構| Schools["學校總覽與詳情頁 Schools"]
    Browse -->|了解規則與聯絡| Info["報名指南 FAQ 與聯絡加盟表單"]
    Browse -->|依目錄尋找課程| ERBCourses["ERB 課程總覽頁 ERB Courses Page"]
    Browse -->|使用關鍵字搜尋欄| SearchBar["全站搜尋欄 Search Bar
    輸入課程、導師或關鍵字直接檢索"]

    ERBCourses --> CourseInfo["課程資訊詳情頁 Course Information Page
    查看課程大綱、全額與資助學費及開辦班別列表"]
    CourseInfo --> ClassDetail["班別詳情頁 Class Detail Page
    查看具體導師、上課地點、開結課日期及剩餘名額"]
    SearchBar -->|點擊搜尋結果直達| ClassDetail

    ClassDetail --> WishCheck{"是否點擊收藏?"}
    WishCheck -->|是 - 已登入用戶| AddWish["HTMX 加入願望清單 Saved Classes"]
    WishCheck -->|否 或 直接報名| ClickApply["點擊立即報名 Apply"]

    ClickApply --> ChoiceForm["步驟一：選擇課程類別 Category
    HTMX 動態載入班別選項，挑選第 1 與第 2 志願 - 第 2 志願可留空"]
    ChoiceForm --> RegForm["步驟二：資訊卡片顯示已選 Class Code 與課程名稱
    填寫個人資料含 HKID 與電郵、申報薪金級別 Salary Range"]
    RegForm --> AccountAndReg["系統核對黑名單並計算學費
    立即建立或綁定 User 與 Student 檔案并寫入 Registration"]

    AccountAndReg --> TestHub["進入測試中心頁面 Test Hub
    列出第 1、第 2 志願測驗狀態 - 豁免者 N/A 直接進入 PENDING"]
    TestHub -->|點擊取消 Cancel| Login["登入頁面 Login"]
    TestHub -->|選擇志願開始測驗| MockTest["線上入學測試頁面 Dummy Test"]

    MockTest --> TestResult{"是否通過測試?"}
    TestResult -->|未通過 FAILED| TestFail["寫入 test_status=FAILED, status=TEST_FAILED
    永久禁止再次報名該班別"]
    TestResult -->|通過 PASSED| TestPass["寫入 test_status=PASSED, status=PENDING
    正式進入排隊隊列並導回主控台"]

    TestPass --> StuDash
    Start -->|點擊右上角登入| Login
    Login --> FirstLogin{"是否為首次臨時密碼登入?"}
    FirstLogin -->|是 - 需重設密碼| ForceReset["強制導向重設密碼頁"]
    ForceReset --> RoleRoute
    FirstLogin -->|否| RoleRoute{"系統判斷 User Type 角色"}

    RoleRoute -->|Student 學生| StuDash["學生主控台 HTMX 側邊欄切換"]
    StuDash --> StuAction{"學生操作"}
    StuAction -->|待測試 PENDING_TEST| RetakeTest["點擊 Take Test 按鈕 ➔ 前往測驗頁補考"]
    RetakeTest --> MockTest
    StuAction -->|排隊中 PENDING| DropOut["主動退出志願 - 無進行中志願才重置報名表"]
    StuAction -->|收到預留名額 OFFERED| OfferChoice{"點擊 Pay & Confirm 或 Decline"}
    OfferChoice -->|Decline 拒絕| NextLine["更新為 DECLINED 並觸發 Signal 遞補下一位候補者"]
    OfferChoice -->|Pay & Confirm 接受| FeeCheck{"該班別是否需繳費 course_fee > 0 ?"}

    FeeCheck -->|是 - 需繳費| Payment["導向該班別 Payment Gateway 付款頁"]
    Payment --> PayResult{"付款是否成功?"}
    PayResult -->|成功 Paid| Enrolled["記錄 PAID、自動更新為 ACCEPTED 並取消另一志願"]
    PayResult -->|失敗或取消| StuDash

    FeeCheck -->|否 - 全額豁免| ConfirmModal["彈出二次確認視窗 Double Confirmation Modal"]
    ConfirmModal -->|確認接受| Enrolled

    StuAction -->|其他分頁| StuTabs["查看已入讀課程、歷史紀錄、通知與個人設定"]

    RoleRoute -->|School Rep 學校代表| SchDash["學校代表主控台 - 數據概覽"]
    SchDash --> SchAction["提交新開班申請與編輯待審班別
    核准達標班別發信與查看確認學生名單"]

    RoleRoute -->|ERB Admin 管理員| AdmDash["Django Admin 管理後台"]
    AdmDash --> AdmAction["審批新開班並生成 12 碼 class code
    拒絕或變更狀態並填寫 admin remarks"]
```
---
### 資料表詳細說明

| 資料表名稱 | 所屬 App | 說明 | 關鍵欄位與限制 |
| :--- | :--- | :--- | :--- |
| **`User`** | `accounts` | 繼承自 `AbstractUser` 的系統登入用戶 | `id` (PK), `email` (唯一登入帳號), `user_type` (`ERB_ADMIN` / `SCHOOL_ADMIN` / `STUDENT`), `user_name`, `user_post`, `contact_no`, `must_change_password`, `is_active`, `school` (FK -> School, `db_column="school_code"`, `CASCADE`), `saved_classes` (M2M -> CourseClass) |
| **`Student`** | `student` | 學生個人檔案與加密敏感資料 | `id` (PK), `student_no` (唯一學員編號，如 `CTJD069EG006001`, 可為空), `user` (OneToOne -> User, `CASCADE`), `english_name`, `chinese_name`, `hkid` (Fernet 欄位加密), `hkid_hash` (SHA-256 唯一索引), `sex` (`M`/`F`), `mobile`, `residential_address`, `corresponding_address`, `employment_status`, `salary_range` (`LOW`/`MIDDLE`/`HIGH`) |
| **`School`** | `school` | 合作學校／教育機構資料 | `school_code` (PK, 4 碼大寫如 `HKCT`), `school_name` (唯一), `phone_no`, `school_address`, `is_active` |
| **`Course`** | `courses` | 系統基礎課程大綱 | `course_code` (PK, 10 碼大寫), `course_name`, `course_description`, `no_of_hours`, `category` (課程範疇), `course_type`, `study_mode` (`FULL_TIME`/`HALF_TIME`), `course_fee` (全額學費), `course_subsidize_fee` (資助學費), `test_needed` (是否需入學測試), `course_effective_date`, `course_expiry_date` |
| **`CourseClass`** | `courses` | 學校基於課程提交的實際開辦班別 | `id` (PK), `class_code` (12 碼唯一編號，審批前可為空), `class_name`, `course` (FK -> Course, `db_column="course_code"`, `PROTECT`), `school` (FK -> School, `db_column="school_code"`, `PROTECT`), `teacher`, `min_students`, `max_students` (`>= min_students`), `class_start_date`, `class_end_date`, `reg_expiry_date`, `venue`, `class_status` (8 階段狀態), `admin_remarks` |
| **`Registration`** | `student` | 學生的志願報名、測試、付款與錄取紀錄 | `id` (PK), `registration_no` (唯一), `user` (FK -> User, `CASCADE`), `course_class` (FK -> CourseClass, `PROTECT`), `choice` (`1` 或 `2`), `email`, `hkid` (加密), `hkid_hash` (查重索引), `class_student_no`, `test_status` (`N/A` / `PENDING_TEST` / `PASSED` / `FAILED`), `course_fee`, `pay_amount`, `pay_by`, `payment_date`, `payment_status`, `registration_date`, `class_offered_at`, `offer_expires_at`, `status` (`PENDING_TEST` / `TEST_FAILED` / `PENDING` / `OFFERED` / `ACCEPTED` / `DECLINED` / `DROPPED` / `COMPLETED`), `dropped_reason` |
| **`Notification`** | `student` | 學生站內即時訊息通知 | `id` (PK), `recipient` (FK -> User, `CASCADE`), `message`, `is_read`, `created_at` |
| **`Announcement`** | `pages` | 系統首頁與最新消息公告 | `id` (PK), `title`, `content`, `published_at`, `is_active`, `author` (FK -> User, `SET_NULL`) |

---
## 全站頁面與內容規劃 (Pages & Content Specification)

### 1. 公開瀏覽與資訊區 (Public Pages)
* **ERB 課程主頁 (ERB Courses Main Page / Index)**：平台首頁入口，展示重點招生消息、熱門課程推介、快速搜尋欄及報名流程導覽。
* **最新消息頁 (News & Announcements Page)**：列出所有由 ERB Admin 發佈的官方公告、報名期通知及系統重要事項。
* **搜尋結果頁 (Search Result Page)**：根據用戶在搜尋欄輸入的關鍵字（課程名稱、導師、學校或課程範疇），即時列出匹配的課程與招生班別，支援點擊直達班別詳情。
* **ERB 課程總覽頁 (ERB Courses Page)**：完整課程目錄，支援按課程範疇與類型（`category` / `course_type`）及修讀模式（全日制 / 半日制）篩選基礎課程。
* **課程資訊詳情頁 (Course Information Page)**：展示單一基礎課程的詳細大綱、修讀時數、全額學費（`course_fee`）與資助學費（`course_subsidize_fee`）及有效日期，並在下方列出全港所有開辦該課程的班別清單供跨校比較。
* **班別詳情頁 (Class Detail Page)**：顯示特定開辦班別的具體資訊，包括 12 碼班別編號（`class_code`）、開辦學校、授課導師、上課地點、開結課日期、目前開班狀態及「收藏／立即報名」入口。
* **合作學校總覽與詳情頁 (Schools Directory & School Detail Page)**：展示所有合作教育機構名單，點擊可進入單一學校頁面查看其簡介、聯絡資訊及該校開辦的所有班別。
* **報名指南與常見問題頁 (How It Works & FAQ Page)**：圖文說明薪金級別學費減免標準、雙志願先確認先得機制及退學限制規則。
* **聯絡我們與學校加盟頁 (Contact & Partnership Page)**：提供查詢與新學校加盟申請表單，提交後自動觸發電郵通知 ERB Admin。

### 2. 報名與測試中心區 (Registration & Test Hub)
* **申請須知與志願選擇頁 (Application Information & Choice Selection Page)**：報名第一步，說明報名條款並透過 HTMX 課程類別連動選單，讓申請人挑選第一志願與第二志願（第二志願可留空）。
* **個人資料申報與自動開戶頁 (Registration Page)**：報名第二步，顯示已選班別代碼與名稱卡片，要求填寫個人資料（含 HKID、中英文姓名、電郵、地址等）及申報薪金級別（`salary_range`）。提交後系統同步核對黑名單、計算應繳學費、寫入 `Registration` 紀錄，並為新訪客自動建立 `User` 與 `Student` 檔案（寄發含臨時密碼之確認信）。
* **測試中心頁面 (Test Hub Page)**：提交報名表後進入的專屬測驗分流頁，列出第 1 與第 2 志願的測驗狀態（獲豁免者 `N/A` 直接進入 `PENDING` 排隊），支援逐一選擇志願開始測驗，或點擊「取消」稍後登入主控台再補考。
* **課程入學測試頁 (Course Admission Test Page)**：線上模擬入學測驗頁面（Dummy Test）；通過者標記 `test_status = PASSED` 並轉為 `PENDING` 正式進入排隊隊列後導回主控台；未通過者記錄 `test_status = FAILED`、`status = TEST_FAILED` 並永久禁止再次報名該班別。

### 3. 帳號認證與學生工作區 (Auth & Student Workspace)
* **系統登入頁 (User Login Page for Dashboard)**：統一登入入口，供學生及學校代表輸入電郵與密碼進入各自的工作區。
* **首次登入強制重設密碼頁 (Force Password Reset Page)**：系統自動開戶並發送臨時密碼的學生，首次登入時必須先設定新密碼方可進入主控台。
* **學生個人主控台 (Student Dashboard)**：透過 HTMX 側邊欄切換多個核心功能模組：
  * **申請狀態與錄取確認 (Pay & Confirm)**：查看進行中志願及班別狀態；待測驗紀錄（`PENDING_TEST`）顯示 **「進行測試 (Take Test)」** 按鈕供補考；排隊中紀錄（`PENDING`）支援主動退出；收到預留名額通知（`OFFERED`）時顯示 **「繳費並確認 (Pay & Confirm)」** 按鈕（需繳費者導向該班別 Payment Gateway 付款後自動確認為 `ACCEPTED`，全額豁免者則彈出二次確認視窗 Double Confirmation Modal）。
  * **已入讀課程**：查看已成功確認入讀（`ACCEPTED`）的班別詳情、班內學號（`class_student_no`）及開課資訊。
  * **願望清單與站內通知**：管理透過 HTMX 收藏的班別，並查看錄取通知與系統訊息。
  * **歷史報名紀錄**：查閱過往已完成、已取消或退學原因（`dropped_reason`）。
* **個人資料設定頁 (User Profile Settings Page)**：供已登入用戶檢視個人帳號與身份資訊（電郵與 HKID 為唯讀不可修改），並更新聯絡電話、通訊地址、就業與薪金級別（`salary_range`）及修改登入密碼。

### 4. 校方與系統管理後台 (School & Admin Panels)
* **學校行政主控台 (School Admin / Representative Page)**：供學校代表管理所屬學校的開班業務，包括提交新開班申請、編輯尚在待審批（`PENDING_APPROVAL`）的班別、在人數達標（`READY_FOR_CONFIRMATION`）時手動核准發送確認信、查看各班確認學生名單與統計數據。
* **ERB 課程與行政管理後台 (Class & ERB Admin Page)**：基於 Django Admin 建構的總管理後台，供 ERB Admin 管理基礎課程（`Course`）、合作學校（`School`）、發佈最新消息（`Announcement`）、審批新開班申請（核准後自動生成 12 碼 `class_code`），以及在拒絕或更改班別狀態時填寫原因日誌（`admin_remarks`）。


---
## 未來擴充與企業級架構演進 (Future Enhancements & Roadmap)

隨著 **ERBeasy** 平台規模擴大，未來版本將朝向完整教務管理、自動化金流退款、高可用性（High Availability）及企業級資訊安全方向演進：

### 1. 平台功能與教務模組擴充 (Feature & Academic Expansion)
* **導師資料維護介面 (Teacher Maintenance Screen)**：將現有 `CourseClass` 中的純文字導師欄位升級為獨立的 `Teacher` 資料表與管理介面，支援學校代表與管理員維護導師資歷、專長領域、授課時間表及避免時間衝突（Time Conflict Check）。
* **動態入學測試題庫維護 (Maintain Test Question Pool)**：將現階段的模擬測試頁升級為完整的題庫管理系統（`Question` & `Option` 資料表），允許按不同基礎課程 (`Course`) 自訂題目、分數權重及及格分數線，並於學生作答後自動批改判定 `test_passed` 結果。
* **完整付款閘道與自動退款機制 (Payment Gateway & Automated Refund)**：串接正式第三方金流 API（如 Stripe / 轉數快 FPS），支援線上即時結算及電子收據；當已繳費學生因班別取消 (`CANCELLED`)、在規定限期前退出或未獲分配學額時，自動觸發原路退款（Refund）流程並記錄交易流水號。
* **職位空缺與就業配對專頁 (Job Opportunity Page)**：建立就業資訊板塊，讓合作企業與學校發佈相關行業職位空缺，為結業學員提供「培訓 ➔ 就業」一條龍對接。
* **多語言介面支援 (Multi-Language Support / i18n)**：導入 Django 國際化框架（`django.utils.translation`），支援繁體中文、簡體中文及英文無縫切換，照顧不同背景及少數族裔學員需要。
* **進階自動化排程任務 (Advanced Daily Scheduled Jobs)**：除現有的每日逾期檢查外，擴充自動報表生成、開課前自動提醒短訊／電郵、退款狀態對帳及定期數據歸檔任務。

### 2. 高可用性與分散式基建架構 (High Availability & Infrastructure)
* **多節點前／後端伺服器叢集 (Multi-Node Frontend & Backend Servers)**：採用水平擴展（Horizontal Scaling）部署多個無狀態（Stateless）Django 應用節點，應對高峰期大量學生同時搶報課程的併發流量。
* **Nginx 反向代理與 DNS 負載均衡 (Nginx & DNS Server)**：透過 DNS 路由與 Nginx 作為反向代理（Reverse Proxy）及負載均衡器（Load Balancer），分發流量至各應用節點並高效處理靜態資源快取。
* **跨站點容災部署 (Cross-Site Servers)**：於不同可用區（Availability Zones）或異地機房部署跨站點伺服器，確保單一機房發生故障時服務仍能無縫切換（Failover）。
* **主從高可用資料庫架構 (Primary & Standby Database in Resilience Mode)**：PostgreSQL 採用高可用容災模式（Resilience Mode）部署，配置主資料庫（Primary）與即時熱備份從屬資料庫（Standby），支援自動故障轉移（Auto-Failover）與讀寫分離。

### 3. 資訊安全與私隱保護強化 (Security & Data Protection)
* **全站與內部通訊加密 (End-to-End HTTPS / TLS Encryption)**：強制全站採用 HTTPS 協定，並確保應用伺服器與資料庫伺服器之間的內部連線亦透過 SSL/TLS 加密傳輸，防止中間人攻擊與竊聽。
* **嚴格身份驗證與權限控管 (Authentication & RBAC Authorization)**：強化學生、學校代表及系統管理員的登入驗證機制（如導入多因素驗證 MFA 與更細緻的角色權限控制 RBAC），確保各級用戶僅能存取其授權範圍內的資源。
