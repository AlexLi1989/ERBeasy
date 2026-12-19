# ERBeasy — 跨校課程與志願報名管理系統

**ERBeasy** 是一個基於 **Django**、**PostgreSQL** 與 **HTMX** 開發的跨校課程報名與智能學額分配平台。系統支援訪客免預先註冊直接報名、入息審查自動計費、線上入學測試、條件式付款閘道及自動開戶發信；在後端則結合 **Django Signals**、**Admin 人工審批把關**與 **Cron Job 定時排程**，實現嚴謹的名額遴選、雙向錄取確認、提早成班判定及候補遞補機制。

---

## Live Demo

https://erbeasy.onrender.com/

---

## 技術棧 (Tech Stack)

* **後端核心框架**：Python 3.14.x + **Django 5.2**
* **模板、樣式與動態交互**：Django Template Engine (DTL) + **Bootstrap 5.3** + `django-widget-tweaks` + **HTMX**（搭配 `django-htmx` 處理第二志願動態排重、密碼即時核對與局部渲染）+ **GLightbox**（合作學校校園相簿燈箱預覽）與原生 JS（支援圖片 Drag & Drop 拖放預覽、5MB 前端驗證及 Session 20 分鐘限時測驗倒數自動交卷）
* **關聯式資料庫與驅動**：**PostgreSQL** + `psycopg2`
* **雲端媒體儲存 (Cloud Media Storage)**：**Cloudinary** + `django-cloudinary-storage` + `Pillow`（統一託管合作學校封面主圖、校園相簿及最新公告主圖，支援模型層 5MB 檔案驗證與刪除／覆蓋時自動清理雲端孤兒檔案）
* **資訊安全與敏感資料加密**：**`cryptography` (Fernet 對稱加密)** 搭配 SHA-256 雜湊索引，實現學生 `HKID` 的資料庫欄位級別加密（Field-Level Encryption）與快速查重；並實作首次登入強制重設密碼（`must_change_password`）防護
* **線上金流整合 (Payment Gateway)**：**Stripe Checkout (`stripe` Python SDK)**（支援動態付款方式、HKD 結帳跳轉、取消重試機制及回調 `Session.retrieve` 付款狀態雙重核實）
* **事件驅動與排程引擎**：
  * **Django Signals**：即時處理達標狀態切換、錄取名單遴選、提早開班判定、雙志願互斥自動棄權（`DROPPED`）及候補遞補連鎖反應
  * **Django Custom Admin Actions**：支援管理員批量審批開班，以及在拒絕／變更狀態時透過中間表單強制記錄原因日誌
  * **Linux Cron Job + Django Management Command**：每日定時掃描 48 小時逾期未確認錄取通知、截止報名班別及已結課班別
* **郵件與開發輔助工具**：Django SMTP Email Backend（自動開戶臨時密碼與錄取通知發信）、`python-dotenv`（環境變數管理）及 `django-debug-toolbar`（SQL `select_related` / `prefetch_related` 查詢效能調優）


---

## 核心業務邏輯與自動化架構

### 1. 智慧報名漏斗、自動開戶與限時測試中心 (Registration Funnel, Auto-Onboarding & Timed Test Hub)
1. **兩步志願報名與自動開戶**：無論是否已登入，用戶皆可透過統一的兩步報名漏斗（`apply_select` ➔ `apply_confirm`）透過 HTMX 動態挑選第一／第二志願（第二志願可留空並自動排除重複選項），填寫個人資料（含 HKID、電郵）及申報入息級別 (`salary_range`：`< $15,000` / `$15,000 – < $25,000` / `≥ $25,000`)。系統核對歷史黑名單與在讀狀態後計算應繳學費 (`course_fee` / `course_subsidize_fee`)，並以資料庫交易（`transaction.atomic`）寫入紀錄：
   * **自動帳號核對**：未註冊訪客自動建立 `STUDENT` 帳號與 `Student` 檔案，並寄發含**臨時密碼**（`must_change_password = True`）之確認信；已註冊會員則直接綁定現有帳號。
   * **初始狀態判定**：需參加測驗的志願設為 `test_status = PENDING_TEST`、`status = PENDING_TEST`；獲豁免測驗的志願設為 `test_status = N/A`、`status = PENDING`（直接進入排隊隊列）。
2. **測試中心與 20 分鐘防作弊限時測驗 (Test Hub & 20-Min Timed Assessment)**：
   * 提交報名表後，若任一志願需參加測驗，系統透過 Session 追蹤報名權限並導向專屬 **測試中心 (Test Hub)** 逐一作答。
   * **防重整計時與自動交卷**：測驗開始時於後端 `request.session` 寫入 20 分鐘截止時間戳（防止重新整理頁面重置時間），前端同步顯示即時倒數計時器並於 `00:00` 到期時自動移除必填限制提交考卷。
   * **中途離開與補考機制**：若學生在 Test Hub 點擊取消或暫時離開，日後登入學生主控台 (Dashboard) 時，對應的 `PENDING_TEST` 紀錄仍會顯示 **「Take Test」** 按鈕供隨時補考。
   * **測驗結果判定**：未通過或超時者標記 `test_status = FAILED`、`status = TEST_FAILED`，永久限制再次報名該班別；通過者標記 `test_status = PASSED`、`status = PENDING`，正式進入排隊隊列。
3. **達標發信與「Stripe 線上付款／免費確認 (Pay & Confirm)」合併機制**：
   * 學生無需在未成班前預先繳費。當班別報名人數達標（`PENDING >= min_students`）並獲校方核准發信後，系統將錄取學生的狀態設為 **`OFFERED`**（有效期 48 小時）。
   * 學生於主控台見到 **`OFFERED`** 紀錄時，點擊 **「Pay & Confirm」** 按鈕：
     * **需繳費學員 (`course_fee > 0`)**：建立 **Stripe Checkout Session** 導向託管結帳頁面完成付款，回調後經 `Session.retrieve` 雙重驗證付款狀態並更新為 **`ACCEPTED`** 與 **`PAID`**。
     * **全額豁免學員 (`course_fee == 0`)**：彈出 **二次確認視窗 (Double Confirmation Modal)**，點擊確認後直接設為 **`ACCEPTED`**，並自動分配班別學號（`class_student_no`）與取消另一志願。

### 2. 志願排隊防呆與互斥限制
* **雙志願鎖定與重置 (Application Lock & Reset)**：只要學生仍有任一進行中志願（`PENDING_TEST`、`PENDING`、`OFFERED`）或已入讀課程（`ACCEPTED`），系統即鎖定新報名申請；必須**所有志願皆已結束**時方允許再次報名。
* **歷史退選／拒絕／不及格限制 (Re-registration Restriction)**：任何曾對特定班別留下 `DROPPED`、`DECLINED` 或 `TEST_FAILED` 紀錄的學生，系統將永久禁止其再次報名該同一班別。
* **互斥錄取連動**：當學生正式接受（`ACCEPTED`）其中一個志願後，Django Signal 會自動將其另一個進行中志願設為 `DROPPED`（註明已接受另一錄取），並即時釋出該名額予其他候補者。

### 3. 班別生命週期狀態 (`CourseClass.class_status` 8 大階段)
1. `PENDING_APPROVAL`：**待管理員審批開班**（校方剛提交，尚未公開招生）
2. `RECRUITING`：**招生中（等待達到最低人數）**（ERB 管理員核准並生成 12 碼 `class_code` 後公開報名，對外顯示為 *Open for Application*）
3. `READY_FOR_CONFIRMATION`：**人數已達標（待校方批准發信）**（有效報名人數已達 `min_students`，等待學校代表於校方主控台核准發信）
4. `SENDING_CONFIRMATIONS`：**發送確認通知中**（已獲校方核准，系統正按志願與時間順序發送 `OFFERED` 確認信，對外顯示為 *Processing Offers*）
5. `OPEN_AVAILABLE`：**已確定開班（仍有剩餘學額）**（確認人數已達 `min_students` 確定成班，但未滿 `max_students`，持續招收與遞補中）
6. `OPEN_FULL`：**已確定開班（名額已滿）**（確認人數已達 `max_students` 上限，停止招收與遞補，對外顯示為 *Class Full*）
7. `CANCELLED`：**已取消／未能成班**（管理員拒絕並填寫原因，或過期且候補耗盡後仍未達 `min_students`）
8. `COMPLETED`：**已結課**（課程已過 `class_end_date` 圓滿結束）

### 4. 自動化招生引擎（Django Signals ＋ 校方／Admin 審批 ＋ Cron Job 協作）
1. **達標自動轉待批 (`PENDING >= min_students`)**：當某班別的有效報名人數達到 `min_students` 時，Django Signal 自動將狀態由 `RECRUITING` 更新為 **`READY_FOR_CONFIRMATION`**，並發送站內通知提醒學校代表登入核准。
2. **雙層人工把關與日誌紀錄**：
   * **ERB Admin**：於 Django Admin 審批新開班申請（核准後自動生成 12 碼 `class_code` 並轉為 `RECRUITING`）；若拒絕或手動變更狀態，須填寫 `admin_remarks` 原因說明。
   * **School Admin**：於校方主控台審視已達標的 `READY_FOR_CONFIRMATION` 班別，點擊 **「Approve & Send Offers」** 將狀態轉為 **`SENDING_CONFIRMATIONS`**。
3. **Signal 啟動遴選與「一退一補」連鎖反應**：
   * 狀態一轉為 `SENDING_CONFIRMATIONS`，Signal 立即按 **`choice`（第 1 志願優先）➔ `registration_date`（報名時間先後）** 排序，挑選最多 `max_students` 名學生設為 `OFFERED`、設定 48 小時 `offer_expires_at`，並發送確認電郵與站內通知。
   * **提早確認開班 (Early Open)**：一旦 `ACCEPTED` 人數達到 `min_students`，系統立即將狀態更新為 **`OPEN_AVAILABLE`**。
   * **持續候補遞補**：即使已轉為 `OPEN_AVAILABLE`，只要有學生 `DECLINED`、`DROPPED` 或超時失效，系統仍自動遞補下一位 `PENDING` 學生，直至 `ACCEPTED == max_students`（轉為 **`OPEN_FULL`**）或候補名單耗盡。
4. **每日定時排程 (`Cron Job` 每日 00:00 執行)**：
   * 執行 `python manage.py check_expirations`：處理超過 48 小時未回覆的 `OFFERED`（轉為 `DECLINED` 並觸發候補遞補）、已過報名截止日（`reg_expiry_date`）且未達標的班別（轉為 `CANCELLED`）及已過 `class_end_date` 的開班（轉為 `COMPLETED`）。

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
    USER }o--o{ COURSE_CLASS : "saves to wishlist"
    USER ||--o{ ANNOUNCEMENT : "publishes"
    USER ||--o{ NOTIFICATION : "receives"

    SCHOOL {
        string school_code PK "max_length=4, uppercase, e.g. HKCT"
        string school_name UK "max_length=200, unique"
        string phone_no "max_length=20"
        string school_address "text"
        image main_image "Cloudinary cover photo (max 5MB, has default)"
        image gallery_image_1 "Cloudinary gallery photo 1 (nullable, max 5MB)"
        image gallery_image_2 "Cloudinary gallery photo 2 (nullable, max 5MB)"
        image gallery_image_3 "Cloudinary gallery photo 3 (nullable, max 5MB)"
        image gallery_image_4 "Cloudinary gallery photo 4 (nullable, max 5MB)"
        image gallery_image_5 "Cloudinary gallery photo 5 (nullable, max 5MB)"
        image gallery_image_6 "Cloudinary gallery photo 6 (nullable, max 5MB)"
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
        string employment_status "max_length=20, choices: UNEMPLOYED/UNDEREMPLOYED/EMPLOYED"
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
        string email FK "to_field=User.email, on_delete=CASCADE"
        string class_code "max_length=12"
        int choice "choices: 1 or 2"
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
        image main_image "Cloudinary banner photo (max 5MB, has default)"
        datetime published_at "auto_now_add=True"
        boolean is_active "default=True"
        int author_id FK "on_delete=SET_NULL, nullable"
    }

    NOTIFICATION {
        int id PK
        int recipient_id FK "on_delete=CASCADE"
        string message "text"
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

    OPEN_AVAILABLE --> OPEN_FULL : 確認人數 == max_students (額滿停止遞補)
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
        UC1("瀏覽首頁輪播、課程與學校相簿 (GLightbox)")
        UC2("收藏感興趣的班別 (Saved Classes)")
        UC3("兩步報名漏斗、入息申報與 20 分鐘限時測試")
        UC4("條件式線上繳費 (Stripe Checkout)")
        UC5("追蹤志願進度、退出或 Accept/Decline 學額")
        UC6("管理個人／學校資料、相簿上傳 (Cloudinary) 與改密")

        UC7("提交／編輯待審批開班申請")
        UC8("核准達標班別發信、查看開班數據與錄取名單")

        UC9("管理基礎課程、學校與發佈最新消息 (含主圖)")
        UC10("審批新開班申請並生成 12 碼 class_code")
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

    %% 階段一：兩步報名、自動開戶與分流
    S->>Web: 兩步報名：選擇志願(第2志願可留空)、填寫個人資料(含 HKID)與入息級別
    Web->>DB: 檢查 HKID / Email 是否有進行中申請或 TEST_FAILED / DROPPED / DECLINED 紀錄
    Web->>Web: 計算應繳學費 (course_fee / course_subsidize_fee)
    alt 訪客電郵尚未註冊
        Web->>DB: 自動建立 User & Student 檔案 (產生臨時密碼 must_change_password=True)
        Web->>Mail: 寄出「帳號建立與報名確認信 ＋ 臨時密碼」
    else 現有會員
        Web->>Mail: 寄出「報名受理確認信」
    end
    Web->>DB: 建立 1 至 2 筆 Registration (需測試則 PENDING_TEST；豁免則 N/A 並直接 PENDING)
    alt 任一志願需測驗 (PENDING_TEST)
        Web-->>S: 導向測試中心頁面 (Test Hub)
    else 全部豁免測驗
        Web-->>S: 直接導向登入 / 學生主控台 (Dashboard)
    end

    %% 階段二：Test Hub 20 分鐘防作弊限時測驗
    alt 學生在 Test Hub 點擊取消 (Cancel)
        S->>Web: 點擊取消 / 稍後再考
        Web-->>S: 導向登入 / 學生主控台 (Dashboard 保留 Take Test 按鈕)
    else 學生開始 20 分鐘限時測驗 (Session 寫入截止時間)
        S->>Web: 作答並提交考卷 (或倒數 00:00 到期自動交卷)
        alt 測試未通過或超時 (FAILED)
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
        Sig->>DB: 更新 CourseClass.class_status = READY_FOR_CONFIRMATION
        Sig->>Mail: 發送站內通知給 School Admin 該班別已達開班門檻，請登入核准
    end

    Sch->>Web: 於學校主控台核實並點擊「Approve & Send Offers」
    Web->>DB: 更新 CourseClass.class_status = SENDING_CONFIRMATIONS
    DB->>Sig: 觸發 CourseClass post_save
    Sig->>DB: 按 choice(1優先) -> registration_date 選出最多 max_students 人設為 OFFERED (48小時有效)
    Sig->>Mail: 發送「預留學額確認信」與站內通知給學生

    %% 階段四：學生 Pay & Confirm (Stripe)、提早成班與一退一補
    alt 學生 A 點擊 Pay & Confirm 接受學額
        S->>Web: 於 Dashboard 點擊 Pay & Confirm
        alt 需繳費 (course_fee > 0)
            Web-->>S: 建立 Stripe Checkout Session 並跳轉託管結帳頁
            S->>Web: 完成線上刷卡付款並回調 payment_success
            Web->>Web: 呼叫 Stripe Session.retrieve 雙重驗證付款狀態
            Web->>DB: 記錄 payment_status=PAID，更新狀態為 ACCEPTED
        else 全額豁免 (course_fee == 0)
            Web-->>S: 顯示二次確認視窗 (Double Confirmation Modal)
            S->>Web: 確認接受學額
            Web->>DB: 更新狀態為 ACCEPTED
        end
        DB->>Sig: 觸發 Registration post_save
        Sig->>DB: 自動編發班別學號 (class_student_no) 並取消另一志願 (DROPPED)
        opt 若 ACCEPTED 人數 >= min_students
            Sig->>DB: 提早更新 CourseClass.class_status = OPEN_AVAILABLE
        end
        opt 若 ACCEPTED 人數 == max_students
            Sig->>DB: 更新 CourseClass.class_status = OPEN_FULL (停止遞補)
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

    Browse -->|查看輪播與公告| News["首頁 News 自動輪播
    最新消息列表與公告詳情頁"]
    Browse -->|查詢合作機構| Schools["學校總覽與詳情頁 Schools
    主圖與 GLightbox 校園相簿燈箱"]
    Browse -->|了解規則與聯絡| Info["報名指南 FAQ 與聯絡加盟表單"]
    Browse -->|依目錄尋找課程| ERBCourses["ERB 課程總覽頁 ERB Courses Page"]
    Browse -->|使用關鍵字搜尋欄| SearchBar["全站搜尋欄 Search Bar
    輸入課程、班別代碼、導師或學校檢索"]

    ERBCourses --> CourseInfo["課程資訊詳情頁 Course Information Page
    查看課程大綱、全額與資助學費及開辦班別列表"]
    CourseInfo --> ClassDetail["班別詳情頁 Class Detail Page
    查看具體導師、上課地點、開結課日期及開班狀態"]
    SearchBar -->|點擊搜尋結果直達| ClassDetail

    ClassDetail --> WishCheck{"是否點擊收藏?"}
    WishCheck -->|是 - 已登入學生| AddWish["加入願望清單 Saved Classes"]
    WishCheck -->|否 或 直接報名| ClickApply["點擊立即報名 Apply"]

    ClickApply --> ChoiceForm["步驟一：挑選課程與第 1 志願
    HTMX 動態載入可選第 2 志願 - 可留空"]
    ChoiceForm --> RegForm["步驟二：資訊卡片顯示已選班別代碼與名稱
    填寫個人資料含 HKID 與電郵、申報入息級別 Salary Range"]
    RegForm --> AccountAndReg["系統核對黑名單與在讀狀態、計算學費
    立即建立或綁定 User 與 Student 檔案並寫入 Registration"]

    AccountAndReg --> NeedTestCheck{"任一志願是否需入學測試?"}
    NeedTestCheck -->|全部豁免 N/A| Login
    NeedTestCheck -->|需測試 PENDING_TEST| TestHub["進入測試中心頁面 Test Hub
    列出第 1、第 2 志願測驗狀態"]

    TestHub -->|點擊取消 Cancel| Login["登入頁面 Login"]
    TestHub -->|選擇志願開始測驗| MockTest["20 分鐘限時線上入學測試
    Session 寫入截止時間・到期自動交卷"]

    MockTest --> TestResult{"是否通過測試?"}
    TestResult -->|未通過或超時 FAILED| TestFail["寫入 test_status=FAILED, status=TEST_FAILED
    永久禁止再次報名該班別"]
    TestResult -->|通過 PASSED| TestPass["寫入 test_status=PASSED, status=PENDING
    正式進入排隊隊列並導回主控台"]

    TestPass --> StuDash
    Start -->|點擊右上角登入| Login
    Login --> FirstLogin{"是否為首次臨時密碼登入?"}
    FirstLogin -->|是 - 需重設密碼| ForceReset["強制導向重設密碼頁"]
    ForceReset --> RoleRoute
    FirstLogin -->|否| RoleRoute{"系統判斷 User Type 角色"}

    RoleRoute -->|Student 學生| StuDash["學生主控台 Student Dashboard"]
    StuDash --> StuAction{"學生操作"}
    StuAction -->|待測試 PENDING_TEST| RetakeTest["點擊 Take Test 按鈕 ➔ 前往測驗頁補考"]
    RetakeTest --> MockTest
    StuAction -->|排隊中 PENDING| DropOut["主動退出志願 - 無進行中志願才重置報名鎖定"]
    StuAction -->|收到預留名額 OFFERED| OfferChoice{"點擊 Pay & Confirm 或 Decline"}
    OfferChoice -->|Decline 拒絕| NextLine["更新為 DECLINED 並觸發 Signal 遞補下一位候補者"]
    OfferChoice -->|Pay & Confirm 接受| FeeCheck{"該班別是否需繳費 course_fee > 0 ?"}

    FeeCheck -->|是 - 需繳費| Payment["跳轉 Stripe Checkout 託管結帳頁"]
    Payment --> PayResult{"付款是否成功?"}
    PayResult -->|成功 Paid| Enrolled["驗證 PAID、更新為 ACCEPTED、編發學號並取消另一志願"]
    PayResult -->|失敗或取消| StuDash

    FeeCheck -->|否 - 全額豁免| ConfirmModal["彈出二次確認視窗 Double Confirmation Modal"]
    ConfirmModal -->|確認接受| Enrolled

    StuAction -->|其他區塊| StuTabs["管理已入讀課程、願望清單、歷史紀錄、通知與個人設定"]

    RoleRoute -->|School Rep 學校代表| SchDash["學校代表主控台 - 數據概覽"]
    SchDash --> SchAction["提交新開班申請與編輯待審班別
    核准達標班別發信、查看錄取名單及編輯學校相簿"]

    RoleRoute -->|ERB Admin 管理員| AdmDash["Django Admin 管理後台"]
    AdmDash --> AdmAction["審批新開班並生成 12 碼 class_code
    拒絕或變更狀態並填寫 admin_remarks・發佈最新消息"]
```
---
### 全站路由與端點一覽 (URL & Endpoints)
```
### 全站路由與端點一覽 (URL & Endpoints)

* `"/"`, `GET`, 首頁（熱門分類、精選課程與最新消息輪播）
* `"/news/"`, `GET`, 最新消息總覽頁（分頁列表）
* `"/news/<int:announcement_id>/"`, `GET`, 單篇公告詳情頁
* `"/search/"`, `GET`, 全站搜尋結果頁（支援關鍵字檢索及瀏覽全部公開班別）
* `"/how-it-works/"`, `GET`, 報名流程指南與常見問題 (FAQ) 頁
* `"/contact/"`, `GET`, 聯絡我們與合作加盟查詢頁
* `"/courses/"`, `GET`, 課程目錄總覽與多條件篩選頁
* `"/courses/<str:course_code>/"`, `GET`, 課程詳情與跨校開辦班別比較頁
* `"/courses/class/<int:pk>/"`, `GET`, 單一開辦班別詳情與報名須知頁
* `"/schools/"`, `GET`, 合作學校機構目錄總覽頁
* `"/schools/<str:school_code>/"`, `GET`, 單一學校詳情、GLightbox 校園相簿與開班列表頁
* `"/accounts/login/"`, `GET / POST`, 系統統一登入頁（依角色自動分流主控台）
* `"/accounts/logout/"`, `POST`, 登出並清除工作階段
* `"/accounts/register/"`, `GET / POST`, 學生手動註冊帳號頁（含 HKID 加密建檔）
* `"/accounts/change-password/"`, `GET / POST`, 首次登入臨時密碼強制重設與主動改密頁
* `"/student/apply/"`, `GET`, 報名第一步：挑選課程及第 1／第 2 志願頁
* `"/student/apply/_second_choice_options/"`, `GET (HTMX)`, 動態載入排除第 1 志願後的第 2 志願下拉選單片段
* `"/student/apply/confirm/"`, `GET / POST`, 報名第二步：填寫個人資料、計算學費及自動開戶建檔
* `"/courses/test-hub/"`, `GET`, 入學測試中心分流頁（顯示第 1、第 2 志願待測狀態）
* `"/courses/test/<int:registration_id>/"`, `GET / POST`, 20 分鐘防作弊限時線上入學測驗頁
* `"/student/dashboard/"`, `GET`, 學生個人主控台（進行中志願、已入讀課程、歷史紀錄、願望清單與通知）
* `"/student/dashboard/edit_profile/"`, `GET / POST`, 學生修改聯絡資料、就業與薪金級別頁
* `"/student/registrations/<int:registration_id>/drop/"`, `POST`, 學生主動退出進行中志願（PENDING / PENDING_TEST）
* `"/student/registrations/<int:registration_id>/decline/"`, `POST`, 學生拒絕預留學額（觸發 Signal 候補遞補）
* `"/student/registrations/<int:registration_id>/confirm_free/"`, `POST`, 全額豁免學員二次確認接受錄取（ACCEPTED）
* `"/student/registrations/<int:registration_id>/confirm_pay/"`, `POST`, 建立 Stripe Checkout Session 並跳轉託管結帳頁
* `"/student/registrations/<int:registration_id>/payment_success/"`, `GET`, Stripe 付款成功回調與 `Session.retrieve` 雙重核實端點
* `"/student/registrations/<int:registration_id>/payment_cancel/"`, `GET`, Stripe 付款取消返回提示端點
* `"/student/classes/<int:class_id>/toggle_save/"`, `POST`, 加入或移除願望清單收藏班別
* `"/student/notifications/<int:notification_id>/delete/"`, `POST`, 刪除單筆站內通知
* `"/student/notifications/clear/"`, `POST`, 一鍵清空所有站內通知
* `"/school/dashboard/"`, `GET`, 學校代表主控台（開班數據統計、開班列表與錄取學生名單）
* `"/school/profile/edit/"`, `GET / POST`, 編輯學校資料與拖放上傳封面主圖／6 張校園相簿（Cloudinary）
* `"/school/classes/create/"`, `GET / POST`, 學校代表提交新開班申請表單
* `"/school/classes/<int:class_id>/edit/"`, `GET / POST`, 學校代表修改待審批（PENDING_APPROVAL）班別資料
* `"/school/classes/<int:class_id>/send_confirmation/"`, `POST`, 學校代表核准已達標班別並發送錄取確認信
* `"/admin/"`, `GET / POST`, Django 總管理員後台（管理課程、學校、公告、批量審批開班及記錄原因日誌）

```
---

## 全站頁面與內容規劃 (Pages & Content Specification)

### 1. 公開瀏覽與資訊區 (Public Pages)
* **首頁 (Index Page)**：平台入口，展示熱門分類排行、精選課程推介、快速搜尋欄、最新公告自動輪播（Carousel）及報名流程導覽。
* **最新消息總覽與詳情頁 (News & Announcement Detail)**：列出所有由系統管理員發佈的官方公告卡片，點擊可進入單篇詳情頁瀏覽主圖、發佈日期與完整內文。
* **搜尋結果頁 (Search Result Page)**：根據用戶輸入的關鍵字（課程名稱、班別編號、導師或學校）即時列出匹配結果，亦支援一鍵瀏覽全部公開招生班別。
* **課程總覽與詳情頁 (Course Directory & Detail)**：提供多條件課程目錄篩選，並可檢視單一課程大綱、修讀時數、學費標準及跨校開辦班別時間比較。
* **班別詳情頁 (Class Detail Page)**：顯示特定班別的開辦學校、授課導師、上課地點、開結課日期、簡化招生狀態標籤及「收藏／立即報名」入口。
* **合作學校總覽與詳情頁 (Schools Directory & Detail)**：展示合作教育機構名單、搜尋與開班統計，點擊可進入單一學校頁面查看聯絡資訊、**GLightbox 校園相簿燈箱**及旗下所有開辦班別。
* **報名指南與常見問題頁 (How It Works & FAQ)**：圖文說明入息級別學費減免標準、雙志願先確認先得機制及退學限制規則。
* **聯絡我們與學校加盟頁 (Contact & Partnership)**：提供一般查詢、ERB 官方聯絡資訊及新學校加盟申請表單。

### 2. 報名與測試中心區 (Registration & Test Hub)
* **志願選擇頁 (Choice Selection Page)**：報名第一步，透過動態連動選單挑選第一志願與可選的第二志願（自動排除重複選項）。
* **個人資料申報與自動開戶頁 (Registration Confirm Page)**：報名第二步，顯示已選班別資訊卡片，填寫個人身份資料並申報入息級別。系統自動核對重複報名與在讀限制、計算應繳學費，並為首次報名的訪客自動建立帳號與寄發臨時密碼確認信。
* **測試中心與 20 分鐘限時測驗 (Test Hub & Timed Admission Test)**：需參加測驗的申請人會進入測試中心逐一作答；測驗設有防重整 20 分鐘倒數計時器（到期自動交卷），亦支援中途取消並於日後登入主控台隨時補考。

### 3. 帳號認證與學生工作區 (Auth & Student Workspace)
* **統一登入與首次強制改密 (Login & Force Password Reset)**：供學生與學校代表登入各自工作區；使用系統臨時密碼首次登入的學生必須先重設新密碼方可繼續操作。
* **學生個人主控台 (Student Dashboard)**：整合多項核心功能模組：
  * **申請進度與錄取確認 (Pay & Confirm)**：追蹤進行中志願狀態、隨時補考、主動退出排隊；收到預留名額後，需繳費者跳轉 **Stripe 線上結帳頁面**完成付款，全額豁免者透過二次確認視窗直接確認入讀。
  * **已入讀課程、願望清單與站內通知**：檢視已確認入讀的班別與專屬班內學號、管理收藏的感興趣班別（支援直接報名或移除），以及清除或刪除站內通知。
  * **歷史報名紀錄與個人設定**：查閱過往已結課、已取消或曾放棄的申請紀錄，並更新聯絡資料、就業與入息級別及登入密碼。

### 4. 校方與系統管理後台 (School & Admin Panels)
* **學校行政主控台 (School Admin Dashboard)**：供學校代表檢視開班數據統計、提交新開班申請、編輯待審批班別、在人數達標時手動核准發送錄取通知、查看錄取學生名單，以及透過**拖放上傳介面維護學校資料與校園相簿**。
* **ERB 總管理後台 (Django Admin)**：供系統管理員維護基礎課程與合作學校、發佈帶圖最新消息、批量審批新開班申請，並在拒絕開班或變更狀態時記錄原因日誌。


---

## 未來擴充與企業級架構演進 (Future Enhancements & Roadmap)

隨著 **ERBeasy** 平台規模擴大，未來版本將朝向完整教務管理、自動化金流退款、高可用性（High Availability）及企業級資訊安全方向演進：

### 1. 平台功能與教務模組擴充 (Feature & Academic Expansion)
* **導師資料維護介面 (Teacher Maintenance Screen)**：將現有 `CourseClass` 中的純文字導師欄位升級為獨立的 `Teacher` 資料表與管理介面，支援學校代表與管理員維護導師資歷、專長領域、授課時間表及自動偵測撞期衝突（Time Conflict Check）。
* **動態入學測試題庫維護 (Maintain Test Question Pool)**：將現階段固定的線上限時考題升級為完整的動態題庫管理系統（`Question` & `Option` 資料表），允許按不同基礎課程 (`Course`) 自訂隨機抽題、分數權重及及格分數線。
* **金流自動退款與 Webhook 對帳機制 (Automated Refund & Stripe Webhooks)**：在現有 Stripe Checkout 線上結帳的基礎上，導入非同步 Webhook 事件監聽與自動原路退款（Refund API）；當已繳費學生因班別取消 (`CANCELLED`) 或於規定限期前退學時，自動觸發退款流程並生成官方電子收據（PDF）。
* **職位空缺與就業配對專頁 (Job Opportunity Page)**：建立就業資訊板塊，讓合作企業與學校發佈相關行業職位空缺，為結業學員提供「培訓 ➔ 就業」一條龍對接。
* **多語言介面支援 (Multi-Language Support / i18n)**：導入 Django 國際化框架（`django.utils.translation`），支援繁體中文、簡體中文及英文無縫切換，照顧不同背景及少數族裔學員需要。
* **進階自動化排程任務 (Advanced Scheduled Jobs)**：除現有的每日逾期檢查外，擴充每月招生統計報表自動生成、開課前 SMS／電郵自動提醒及定期數據歸檔任務。

### 2. 高可用性與分散式基建架構 (High Availability & Infrastructure)
* **多節點無狀態應用叢集 (Multi-Node Stateless Servers)**：將現有的 Django Session 遷移至 Redis 集中儲存，並採用水平擴展（Horizontal Scaling）部署多個無狀態 Django 應用節點，應對高峰期大量學生同時搶報課程的併發流量。
* **Nginx 反向代理與 DNS 負載均衡 (Nginx & DNS Load Balancing)**：透過 DNS 路由與 Nginx 作為反向代理（Reverse Proxy）及負載均衡器（Load Balancer），分發流量至各應用節點並加速靜態資源傳遞。
* **跨站點容災部署 (Cross-Site Failover)**：於不同可用區（Availability Zones）部署跨站點伺服器，確保單一機房發生故障時服務仍能無縫切換（Failover）。
* **主從高可用資料庫架構 (Primary & Standby Database)**：PostgreSQL 採用高可用容災模式（Resilience Mode）部署，配置主資料庫（Primary）與即時熱備份從屬資料庫（Standby），支援自動故障轉移（Auto-Failover）與讀寫分離。

### 3. 資訊安全與合規強化 (Security & Compliance)
* **全站與內部通訊加密 (End-to-End HTTPS / TLS Encryption)**：在正式生產環境中強制全站採用 HTTPS 協定，並確保應用伺服器與資料庫伺服器之間的內部連線亦透過 SSL/TLS 加密傳輸。
* **多因素驗證與操作審計追蹤 (MFA & Audit Trail)**：為管理員與學校代表帳號導入多因素驗證（MFA），並建立不可竄改的敏感操作審計日誌（Audit Log），記錄所有人工覆寫學額、退款與 HKID 查閱行為。
