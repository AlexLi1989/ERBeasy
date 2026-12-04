# ERBeasy — 跨校課程與志願報名管理系統

**ERBeasy** 是一個基於 **Django**、**PostgreSQL** 與 **HTMX** 開發的跨校課程報名與智能學額分配平台。系統支援訪客免預先註冊直接報名、入息審查自動計費、線上入學測試、條件式付款閘道及自動開戶發信；在後端則結合 **Django Signals**、**Admin 人工審批把關**與 **Cron Job 定時排程**，實現嚴謹的名額遴選、雙向錄取確認、提早成班判定及候補遞補機制。

---

## 技術棧 (Tech Stack)

* **後端核心框架**：Python 3.x + Django 5.x
* **模板與動態交互**：Django Template Engine (DTL) + HTML5 / CSS3 + **HTMX**（負責側邊欄局部載入、願望清單收藏與即時狀態切換，無重型前端框架）
* **關聯式資料庫**：**PostgreSQL**
* **金流整合 (Payment Gateway)**：第三方付款閘道（如 Stripe / 模擬金流介面，處理需繳費課程之線上付款）
* **事件驅動與排程引擎**：
  * **Django Signals**：即時處理達標狀態切換、錄取名單遴選、提早開班判定及候補遞補連鎖反應
  * **Django Custom Admin Actions**：支援管理員批量批准達標班別發信，以及在拒絕／變更狀態時透過中間表單強制記錄原因日誌
  * **Linux Cron Job + Django Management Command**：每日 `00:00` 定時掃描逾期確認、截止班別及已結課班別
* **郵件通知服務**：Django SMTP Email Backend（發送自動開戶臨時密碼、報名確認信、預留學額通知及加盟查詢電郵）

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

### 1. 智慧報名漏斗與自動開戶流程 (Registration Funnel & Auto-Onboarding)
1. **個人資料與入息申報**：無論是否已登入，用戶點擊班別「Apply」後需填寫個人資料（含電郵）、挑選第一／第二志願，並申報入息水平 (`income_level`)。系統依入息級別與課程標準學費 (`base_fee`) 自動計算應繳費用 (`fee_amount`)。
2. **線上入學測試 (Interview Test — 現階段採用模擬靜態頁面)**：
   * 提交資料後進入線上測試頁面；若未通過測試 (`test_passed = False`) 則終止報名，通過者方可進入下一階段。
   * *架構擴充說明*：現階段（MVP）因尚未導入正式題庫資料，測試頁面採用靜態模擬頁（Dummy Static Page）供流程驗證；資料庫已透過 `Registration.test_passed` 布林欄位解耦介面，日後只需新增題庫資料表並替換視圖批改邏輯即可無痛升級，無需更動核心招生引擎。
3. **條件式付款閘道 (Conditional Payment Gateway)**：若計算後學費大於 0 (`fee_amount > 0`)，系統導向至付款閘道完成繳費；若獲全額豁免 (`fee_amount == 0`) 則直接跳過付款步驟。
4. **成功提示與自動開戶發信**：
   * 畫面上彈出「報名成功」通知視窗 (Modal / Page)，並正式產生兩筆狀態為 `PENDING` 的 `Registration` 排隊紀錄。
   * **自動帳號核對**：未註冊訪客自動建立 `STUDENT` 帳號並寄發含**臨時密碼**（`must_change_password = True`）之確認信；已註冊會員則直接綁定現有帳號並寄發標準確認信。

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
## 資料庫設計 (Database Schema & ERD)

### 實體關聯圖 (Entity Relationship Diagram)

```mermaid
erDiagram
    SCHOOL ||--o{ USER : "has representatives"
    SCHOOL ||--o{ CLASS : "offers"
    COURSE ||--o{ CLASS : "defines"
    USER ||--o{ REGISTRATION : "submits"
    CLASS ||--o{ REGISTRATION : "receives"
    USER }o--o{ CLASS : "saves to wishlist"
    USER ||--o{ ANNOUNCEMENT : "publishes"
    USER ||--o{ NOTIFICATION : "receives"

    SCHOOL {
        int id PK
        string name UK
        string address
        string contact_email
        string contact_phone
    }

    USER {
        int id PK
        string first_name
        string last_name
        string email UK
        string password
        date birthday
        string role "ADMIN / SCHOOL_REP / STUDENT"
        string income_level "LOW / MIDDLE / HIGH"
        boolean must_change_password
        int school_id FK "Nullable, for School Rep"
    }

    COURSE {
        int id PK
        string title
        string field_of_subject
        string study_mode "FULL_TIME / HALF_TIME"
        decimal base_fee
        date effective_date
        decimal attending_hours
        text description
    }

    CLASS {
        int id PK
        int course_id FK
        int school_id FK
        string teacher
        int min_students
        int class_size
        date start_date
        date end_date
        date expiry_date
        string venue
        string status "8 stages (see docs)"
        text admin_remarks "Nullable, reason log"
    }

    REGISTRATION {
        int id PK
        int student_id FK
        int class_id FK
        int choice "1 (1st Choice) or 2 (2nd Choice)"
        boolean test_passed
        decimal fee_amount
        string payment_status "NOT_REQUIRED / UNPAID / PAID"
        datetime created_at
        datetime offer_expires_at "Nullable"
        string status "PENDING / OFFERED / ACCEPTED / DECLINED / DROPPED / UNSUCCESSFUL"
    }

    ANNOUNCEMENT {
        int id PK
        string title
        text content
        datetime published_at
        boolean is_active
        int author_id FK
    }

    NOTIFICATION {
        int id PK
        int recipient_id FK
        string message
        boolean is_read
        datetime created_at
    }
```

### 資料表詳細說明

| 資料表名稱 | 所屬 App | 說明 | 關鍵欄位與限制 |
| :--- | :--- | :--- | :--- |
| **`User`** | `accounts` | 繼承自 `AbstractUser` 的系統用戶 | `first_name`, `last_name`, `email` (唯一登入帳號), `birthday`, `role`, `income_level`, `must_change_password`, `school` (FK), `saved_classes` (M2M -> Class) |
| **`School`** | `school` | 合作學校／教育機構資料 | `name` (唯一), `address`, `contact_email`, `contact_phone` |
| **`Course`** | `courses` | 系統基礎課程大綱 | `id`, `title`, `field_of_subject`, `study_mode` (全日/半日制), `base_fee` (標準學費), `effective_date`, `attending_hours`, `description` |
| **`Class`** | `courses` | 學校基於課程提交的實際班別 | `course` (FK), `school` (FK), `teacher`, `min_students`, `class_size`, `start_date`, `end_date`, `expiry_date`, `venue`, `status` (8 階段狀態), `admin_remarks` (審批/變更原因) |
| **`Registration`** | `student` | 學生的志願報名、測試、付款與錄取紀錄 | `student` (FK), `class` (FK), `choice` (1 或 2), `test_passed`, `fee_amount`, `payment_status`, `created_at`, `offer_expires_at`, `status` |
| **`Notification`** | `student` | 學生站內即時訊息通知 | `recipient` (FK -> User), `message`, `is_read`, `created_at` |
| **`Announcement`** | `pages` | 系統首頁與最新消息公告 | `title`, `content`, `published_at`, `is_active`, `author` (FK) |
