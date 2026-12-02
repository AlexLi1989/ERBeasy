# 跨校課程與志願報名管理系統 (Multi-School Course & Class Registration System)

這是一個基於 **Django**、**PostgreSQL** 與 **HTMX** 開發的跨校課程報名與智能學額分配平台。系統支援多間學校提交開班申請，讓學生按「第一、第二志願」報名，並結合 **Django Signals** 與 **Cron Job 定時排程**，實現全自動名額遴選、雙向錄取確認、提早成班判定及候補遞補機制。

---

## 技術棧 (Tech Stack)

* **後端核心框架**：Python 3.x + Django 5.x
* **模板與動態交互**：Django Template Engine (DTL) + HTML5 / CSS3 + **HTMX**（負責側邊欄局部載入、願望清單收藏與即時狀態切換，無重型前端框架）
* **關聯式資料庫**：**PostgreSQL**
* **事件驅動與排程引擎**：
  * **Django Signals**：即時處理達標遴選、提早開班判定及候補遞補連鎖反應
  * **Linux Cron Job + Django Management Command**：每日 `00:00` 定時掃描逾期確認與截止班別
* **郵件通知服務**：Django SMTP Email Backend（發送預留學額確認信與加盟查詢通知）

---

## 專案目錄結構 (Folder Structure)

```text
course_registration_system/
├── config/                         # Django 專案核心設定 (startproject)
│   ├── __init__.py
│   ├── settings.py                 # PostgreSQL、SMTP 及註冊所有 Apps
│   ├── urls.py                     # 總路由分發 (include 各 App 的 urls.py)
│   └── wsgi.py / asgi.py
│
├── accounts/                       # App 1: 帳號認證與共用設定 (startapp accounts)
│   ├── migrations/
│   ├── admin.py                    # 註冊自訂 User 模型
│   ├── forms.py                    # 登入、註冊、修改個人資料與密碼表單
│   ├── models.py                   # 自訂 User 模型 (含角色區分與 saved_classes 收藏關聯)
│   ├── urls.py                     # 登入、登出、註冊、Profile Settings 路由
│   └── views.py                    # 帳號認證與個人資料設定視圖
│
├── student/                        # App 2: 學生端功能與招生引擎 (startapp student)
│   ├── management/
│   │   └── commands/
│   │       └── check_expirations.py # 每日 00:00 Cron Job 執行的逾期檢查指令
│   ├── migrations/
│   ├── admin.py                    # 註冊 Registration, Notification
│   ├── apps.py                     # 註冊 Signals (ready 方法)
│   ├── forms.py                    # 第一、第二志願報名表單
│   ├── models.py                   # Registration (報名紀錄), Notification (站內通知) 模型
│   ├── signals.py                  # 達標遴選、提早開班、一退一補連鎖反應與通知邏輯
│   ├── urls.py                     # 學生 Dashboard、報名、退出、Accept/Decline 確認、收藏路由
│   └── views.py                    # 學生主控台、HTMX 局部切換、歷史紀錄與通知中心視圖
│
├── school/                         # App 3: 學校資料與校方管理 (startapp school)
│   ├── migrations/
│   ├── admin.py                    # 註冊 School 模型
│   ├── forms.py                    # 學校代表提交／修改開班申請表單
│   ├── models.py                   # School 模型
│   ├── urls.py                     # 學校總覽/詳情頁、校方 Dashboard、開班管理與名單路由
│   └── views.py                    # 公開學校介紹、校方開班管理與數據概覽視圖
│
├── courses/                        # App 4: 課程大綱與開辦班別 (startapp courses)
│   ├── migrations/
│   ├── admin.py                    # 註冊 Course, Class (Django Admin 審批開班)
│   ├── models.py                   # Course, Class 模型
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
│   ├── accounts/                   # 登入、註冊、個人資料設定
│   ├── student/                    # 學生 Dashboard、歷史紀錄、收藏清單
│   ├── school/                     # 學校總覽與詳情頁、學校代表 Dashboard、開班表單
│   ├── courses/                    # 課程總覽與課程詳情頁
│   ├── pages/                      # 首頁、最新消息、FAQ 指南、聯絡我們
│   └── partials/                   # HTMX 局部更新片段 (側邊欄內容、報名表、通知列表、收藏按鈕)
│
├── static/                         # 靜態資源 (原生 CSS, 圖片)
├── .env.example                    # 環境變數範本 (PostgreSQL, Secret Key, SMTP)
├── manage.py
├── requirements.txt                # Python 依賴套件清單 (含 psycopg[binary])
└── README.md
```

---

## 全站頁面與功能架構

### 1. 公開資訊與行銷區（所有訪客）
* **首頁與最新消息頁 (Index & News)**：展示最新招生通告、重要日期及精選課程入口。
* **課程與班別總覽頁 (Course & Class Catalog)**：瀏覽所有基礎課程及各校開辦的班別，支援按學科領域與修讀模式（全日制 / 半日制）篩選。
* **課程詳情頁 (Course Detail)**：查看單一課程大綱、修讀時數，並跨校比較所有開辦該課程的班別時間與地點。
* **合作學校總覽與詳情頁 (Schools Directory & Detail)**：瀏覽所有合作學校名單，並進入單一學校頁面查看其背景、聯絡方式及旗下招生班別。
* **報名指南與常見問題 (How It Works & FAQ)**：視覺化說明雙志願排隊規則、候補遞補機制與退選限制。
* **聯絡我們與學校加盟 (Contact & Partner With Us)**：提供一般查詢及新學校申請加入平台的聯絡表單（提交後直接觸發系統電郵通知管理員）。

### 2. 用戶工作區（透過 HTMX 側邊欄與局部元件流暢切換）
* **學生 (Student)**：
  * **志願報名表**：挑選 **第一志願 (1st Choice)** 與 **第二志願 (2nd Choice)** 提交申請（支援直接從收藏清單帶入）。
  * **個人主控台 (Dashboard)**：即時追蹤排隊狀態、在 `PENDING` 階段主動退出，或於限期 (`offer_expires_at`) 內 **接受 (Accept)** / **拒絕 (Decline)** 預留學額。
  * **我的收藏 / 願望清單 (Saved Classes / Wishlist)**：透過 HTMX 一鍵收藏感興趣的班別，方便日後報名比較。
  * **站內通知中心 (In-App Notifications)**：即時接收預留學額、候補遞補成功及開班確認通知。
  * **歷史報名紀錄 (History)**：查閱過往已完成、已取消、曾退出或被拒絕的申請紀錄。
  * **個人資料設定 (Profile Settings)**：更新個人基本資料及修改登入密碼。
* **學校代表 (School Representative)**：
  * **開班數據概覽 (Analytics Summary)**：查看該校總開班數、總確認收生人數及平均滿座率。
  * **開班申請與管理 (Class Management)**：基於現有 `Course` 提交開班申請；在管理員審批前 (`PENDING_APPROVAL`) 可修改班別細節或撤回申請，並可查看各班確認學生名單。
  * **個人資料設定 (Profile Settings)**：管理代表帳號資料與密碼。
* **系統管理員 (Django Admin)**：
  * 管理基礎課程 (`Course`)、學校 (`School`)、發佈最新消息 (`Announcement`) 及審批開班申請 (`Class`)。

---

## 核心業務邏輯與自動化架構

### 1. 志願報名與防呆限制
* **雙志願獨立紀錄**：學生提交申請時，`Registration` 資料表會產生 2 筆獨立紀錄（分別標記 `choice = 1` 與 `choice = 2`）。
* **雙志願鎖定與重置 (Application Lock & Reset)**：若學生僅退出其中一個志願，系統不會開放重新報名；必須**兩個志願皆已退出（或全數結束）**時，Dashboard 才會重新顯示初始報名表。
* **歷史退選／拒絕限制 (Re-registration Restriction)**：任何曾對特定班別執行過主動退出 (`DROPPED`) 或拒絕確認 (`DECLINED`) 的學生，系統將永久限制其再次報名該同一班別。
* **互斥錄取連動**：當學生正式接受（`ACCEPTED`）其中一個志願後，系統會自動取消其另一個志願，並即時釋出該名額予其他候補者。

### 2. 自動化招生引擎（Django Signals ＋ Cron Job 雙軌協作）
* **即時事件驅動 (`Django Signals`)**：
  1. **達標觸發遴選 (`PENDING >= min_students`)**：班別狀態轉為 `AWAITING_CONFIRMATION`，嚴格按 **`choice`（第 1 志願優先）➔ `created_at`（報名時間先後）** 排序，挑選最多 `class_size` 名學生設為 `OFFERED`、設定 `offer_expires_at`，並同步發送確認電郵與站內通知 (`Notification`)。
  2. **提早確認開班 (Early Open)**：一旦確認接受 (`ACCEPTED`) 人數達到 `min_students`，系統立即將 `Class` 狀態更新為正式開班 (**`OPEN`**)。
  3. **持續候補遞補 (Continuous Chain Reaction)**：即使班別已轉為 `OPEN`，只要有任何學生拒絕 (`DECLINED`)、被連動取消 (`DROPPED`) 或超時失效，系統仍會自動遞補下一位 `PENDING` 學生為 `OFFERED` 並寄出通知。
  4. **終止條件**：當 `ACCEPTED == class_size`（名額全滿）或再無任何 `PENDING` 候補學生時，停止發送新 Offer。
* **每日定時排程 (`Cron Job` 每日 00:00 執行)**：
  * 透過自訂管理指令 `python manage.py check_expirations` 每日凌晨準時掃描：
    1. **逾期確認處理**：將所有超過 `offer_expires_at` 仍未回覆的 `OFFERED` 紀錄標記為 `DECLINED`（自動觸發上述 Signal 遞補下一位候補者）。
    2. **逾期班別結算**：將所有已過 `expiry_date` 且確認人數仍不足 `min_students` 的班別標記為 `CANCELLED`。

---

## 系統設計與資料模型 (System Design & Data Model)

本節整合主要使用者目標、雙志願招生流程，以及支援跨校開班與自動遴選的資料模型。圖中實體名稱對應 Django 模型；欄位及限制是建議的實作基準，應與實際 `models.py` 保持一致。

### 使用案例圖 (Use Case Diagram)

```mermaid
flowchart LR
    Visitor[訪客]
    Student[學生]
    Rep[學校代表]
    Admin[系統管理員]
    Scheduler[每日排程]
    Mail[SMTP 郵件服務]

    subgraph Platform[跨校課程與志願報名管理系統]
        UC1([瀏覽課程與班別])
        UC2([瀏覽學校與公告])
        UC3([註冊／登入與管理個人資料])
        UC4([收藏班別])
        UC5([提交第一、第二志願])
        UC6([查詢報名狀態與通知])
        UC7([接受／拒絕 Offer 或退出候補])
        UC8([管理學校資料與代表帳號])
        UC9([提交／修改／撤回開班申請])
        UC10([查看開班數據與確認名單])
        UC11([管理課程、公告及審批班別])
        UC12([逾期 Offer 與班別結算])
        UC13([遴選、候補遞補及開班判定])
        UC14([發送電郵與站內通知])
    end

    Visitor --> UC1
    Visitor --> UC2
    Visitor --> UC3
    Student --> UC3
    Student --> UC4
    Student --> UC5
    Student --> UC6
    Student --> UC7
    Rep --> UC3
    Rep --> UC9
    Rep --> UC10
    Admin --> UC8
    Admin --> UC11
    Scheduler --> UC12
    UC5 --> UC13
    UC7 --> UC13
    UC12 --> UC13
    UC13 --> UC14
    UC14 --> Mail
    UC14 --> Student
```

### 志願報名與錄取序列圖 (Registration & Offer Sequence)

以下展示學生同時提交兩個志願後，系統按第一志願優先、再按報名時間遴選，並在接受或拒絕後自動處理另一志願及候補名額的主要流程。排程逾期處理亦納入其中。

```mermaid
sequenceDiagram
    actor Student as 學生
    participant UI as Django/HTMX 頁面
    participant View as Registration View
    participant DB as PostgreSQL
    participant Signal as Django Signal 招生引擎
    participant Mail as SMTP 郵件服務
    participant Cron as 每日 Cron Command

    Student->>UI: 選擇第一、第二志願並提交
    UI->>View: POST 報名資料
    View->>DB: 驗證鎖定、重複班別及退選限制
    alt 資料有效
        View->>DB: 建立兩筆 Registration (choice=1,2)
        DB-->>Signal: 報名新增事件
        Signal->>DB: 檢查班別門檻並依 choice、created_at 排序
        opt 班別達到遴選門檻且仍有名額
            Signal->>DB: 將合資格候補者設為 OFFERED 並設定到期時間
            Signal->>DB: 建立站內 Notification
            Signal->>Mail: 發送預留學額確認信
            Mail-->>Student: Offer 通知
        end
        View-->>UI: 顯示報名及候補狀態
        UI-->>Student: 更新 Dashboard
    else 資料無效
        View-->>UI: 回傳欄位錯誤或限制原因
        UI-->>Student: 顯示錯誤
    end

    opt 學生在期限內接受 Offer
        Student->>UI: 接受 Offer
        UI->>View: POST Accept
        View->>DB: Registration.status = ACCEPTED
        View->>DB: 取消另一志願 (DROPPED)
        DB-->>Signal: 狀態變更事件
        Signal->>DB: 更新成班狀態；釋出的席位可遞補
        Signal->>DB: 建立通知
        Signal->>Mail: 發送結果通知（如適用）
    end

    opt 學生拒絕或 Offer 逾期
        Student->>UI: 拒絕 Offer
        UI->>View: POST Decline
        View->>DB: Registration.status = DECLINED
    end
    Cron->>DB: 每日掃描已逾期 OFFERED 與截止班別
    Cron->>DB: 將逾期 OFFERED 更新為 DECLINED
    DB-->>Signal: 狀態變更事件
    Signal->>DB: 遞補下一位 PENDING 候補者
    Signal->>DB: 建立 Notification 並設定新 Offer 到期時間
    Signal->>Mail: 發送遞補確認信
    Mail-->>Student: 新 Offer 通知
```

### 資料庫 Schema

| 實體 / Django 模型 | 主要欄位 | 關聯與建議限制 |
| :--- | :--- | :--- |
| `User` (`accounts`) | `id`, `email`, `password`, `first_name`, `last_name`, `birthday`, `role`, `school_id` | `email` 唯一；繼承 `AbstractUser`；`school_id` 對學生可為空，學校代表關聯所屬學校；`saved_classes` 與 `Class` 多對多。 |
| `School` (`school`) | `id`, `name`, `address`, `contact_email`, `contact_phone` | `name` 唯一；一校可有多位代表及多個班別。 |
| `Course` (`courses`) | `id`, `title`, `field_of_subject`, `study_mode`, `effective_date`, `attending_hours`, `description` | `study_mode` 使用受控選項（如 `FULL_TIME` / `HALF_TIME`）；一課程可開設多班。 |
| `Class` (`courses`) | `id`, `course_id`, `school_id`, `teacher`, `min_students`, `class_size`, `start_date`, `end_date`, `expiry_date`, `venue`, `status` | FK 至 `Course`、`School`；`class_size > 0`、`min_students <= class_size`；`status` 使用受控狀態。 |
| `Registration` (`student`) | `id`, `student_id`, `class_id`, `choice`, `created_at`, `offer_expires_at`, `status` | FK 至 `User`、`Class`；`choice` 僅允許 1 或 2；建議索引 `(class_id, status, choice, created_at)`，另以交易／鎖定避免超額 Offer。每一志願各自一筆紀錄。 |
| `Notification` (`student`) | `id`, `recipient_id`, `message`, `is_read`, `created_at` | FK 至 `User`；一位使用者可有多則通知。 |
| `Announcement` (`pages`) | `id`, `title`, `content`, `published_at`, `is_active`, `author_id` | `author_id` FK 至發布公告的 `User`；可為空值以支援系統產生公告（如採此設計）。 |
| `SavedClass`（建議明確 through 模型） | `id`, `user_id`, `class_id`, `created_at` | 若收藏需記錄時間或防止重複，使用 through 模型並對 `(user_id, class_id)` 設唯一限制；否則可直接使用 Django ManyToManyField 自動中介表。 |

#### 實體關聯圖 (Entity Relationship Diagram)

```mermaid
erDiagram
    SCHOOL ||--o{ USER : "has representatives"
    SCHOOL ||--o{ COURSE_CLASS : "offers"
    COURSE ||--o{ COURSE_CLASS : "defines"
    USER ||--o{ REGISTRATION : "submits"
    COURSE_CLASS ||--o{ REGISTRATION : "receives"
    USER ||--o{ SAVED_CLASS : "saves"
    COURSE_CLASS ||--o{ SAVED_CLASS : "is saved"
    USER ||--o{ NOTIFICATION : "receives"
    USER o|--o{ ANNOUNCEMENT : "authors"

    SCHOOL {
        bigint id PK
        string name UK
        string address
        string contact_email
        string contact_phone
    }
    USER {
        bigint id PK
        string email UK
        string password
        string first_name
        string last_name
        date birthday
        string role
        bigint school_id FK
    }
    COURSE {
        bigint id PK
        string title
        string field_of_subject
        string study_mode
        date effective_date
        decimal attending_hours
        text description
    }
    COURSE_CLASS {
        bigint id PK
        bigint course_id FK
        bigint school_id FK
        string teacher
        int min_students
        int class_size
        date start_date
        date end_date
        date expiry_date
        string venue
        string status
    }
    REGISTRATION {
        bigint id PK
        bigint student_id FK
        bigint class_id FK
        smallint choice
        datetime created_at
        datetime offer_expires_at
        string status
    }
    SAVED_CLASS {
        bigint id PK
        bigint user_id FK
        bigint class_id FK
        datetime created_at
    }
    NOTIFICATION {
        bigint id PK
        bigint recipient_id FK
        text message
        boolean is_read
        datetime created_at
    }
    ANNOUNCEMENT {
        bigint id PK
        string title
        text content
        datetime published_at
        boolean is_active
        bigint author_id FK
    }
```

> **實作一致性提醒：** 每次提交雙志願表單時，伺服器端先驗證第一志願與第二志願的班別不同，再查詢該學生的報名歷史，依既定退選／拒絕限制檢查兩個所選班別是否曾被申請；若任一檢查不通過，拒絕整次提交且不建立任何 `Registration` 紀錄。通過後，每個志願各建立一筆紀錄（`choice=1`、`choice=2`），以保留兩個志願各自的狀態與報名時間。避免以 `(student_id, class_id)` 的全域唯一限制取代歷史規則，否則可能妨礙歷史紀錄與其餘允許的報名流程。收藏關聯若使用 Django 自動 M2M 中介表，ERD 中的 `SAVED_CLASS` 代表該中介表，而非必須新增獨立模型。
