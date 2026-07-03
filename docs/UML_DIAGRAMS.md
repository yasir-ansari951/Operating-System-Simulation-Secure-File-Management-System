# UML Diagrams

The diagrams are written in Mermaid syntax and can be rendered by Markdown tools that support Mermaid.

## Component Diagram

```mermaid
flowchart LR
    Main[main.py] --> GUI[gui.py<br/>PySide6 Dark UI]
    GUI --> Auth[authentication.py]
    GUI --> Enc[encryption.py]
    GUI --> Dec[decryption.py]
    GUI --> Vault[key_vault.py]
    GUI --> Stats[statistics.py]
    GUI --> Reports[reports.py]
    GUI --> Users[user_management.py]
    GUI --> Control[control_panel.py]
    Control --> Monitor[system_monitor.py]
    Control --> DB
    Auth --> DB[database.py]
    Enc --> DB
    Enc --> Vault
    Dec --> DB
    Dec --> Auth
    Dec --> Vault
    Vault --> DB
    Stats --> DB
    Reports --> DB
    DB --> SQLite[(ransomware.db)]
    DB --> LogFile[logs/activity.log]
    Enc --> Sandbox[(sandbox/)]
    Dec --> Sandbox
    Reports --> ReportFiles[(reports/)]
```

## Safe Simulation Workflow

```mermaid
sequenceDiagram
    actor User
    participant GUI
    participant Encryptor
    participant Vault
    participant DB
    participant Sandbox

    User->>GUI: Select sandbox and filters
    GUI->>Encryptor: encrypt_files()
    Encryptor->>Sandbox: Discover supported files only
    Encryptor->>Vault: Store encrypted Fernet key
    Vault->>DB: Insert key metadata
    loop Each supported file
        Encryptor->>Sandbox: Validate path inside sandbox
        Encryptor->>Sandbox: Write .safeenc token
        Encryptor->>Sandbox: Remove original after safe write
        Encryptor->>DB: Insert file record and log event
    end
    Encryptor->>Sandbox: Create educational ransom note
    Encryptor->>DB: Store statistics
    Encryptor-->>GUI: Return key identifier and Fernet key
```

## Recovery Workflow

```mermaid
sequenceDiagram
    actor Admin
    participant GUI
    participant Auth
    participant Vault
    participant Decryptor
    participant DB
    participant Sandbox

    Admin->>GUI: Enter password and key / recover vault key
    GUI->>Vault: recover_key_authorized()
    Vault->>Auth: Verify admin role and password
    Vault-->>GUI: Fernet key
    GUI->>Decryptor: decrypt_files()
    Decryptor->>Auth: Verify password
    Decryptor->>Sandbox: Validate encrypted file path
    Decryptor->>Decryptor: Validate key before writes
    loop Each encrypted file
        Decryptor->>Sandbox: Decrypt .safeenc
        Decryptor->>Sandbox: Restore original file safely
        Decryptor->>Sandbox: Remove .safeenc after restore
        Decryptor->>DB: Update file record and log event
    end
    Decryptor->>DB: Store recovery statistics
    Decryptor-->>GUI: Recovery result
```

## Class Diagram

```mermaid
classDiagram
    class SafeRansomwareApp {
      +navigate(page)
      +select_sandbox()
      +start_encryption()
      +start_decryption()
      +generate_reports()
    }
    class SafeEncryptor {
      +sandbox: Path
      +username: str
      +encrypt_files() dict
    }
    class SafeDecryptor {
      +sandbox: Path
      +username: str
      +decrypt_files() dict
    }
    class KeyVault {
      +store_key(key, metadata, username) str
      +decrypt_key(key_identifier) bytes
      +recover_key_authorized(id, user, password) bytes
      +backup_key(id, username) Path
    }
    class UserManager {
      +list_users()
      +add_user(username, password, role)
      +delete_user(user_id)
      +change_password(username, password)
    }
    class ReportGenerator {
      +generate_csv_report() Path
      +generate_excel_report() Path
      +generate_pdf_report() Path
      +export_logs() Path
    }
    class ControlPanelService {
      +snapshot() dict
      +top_processes(limit) list
      +project_health() dict
      +optimize_application_memory(username) dict
      +recent_task_events(limit) list
    }
    SafeRansomwareApp --> SafeEncryptor
    SafeRansomwareApp --> SafeDecryptor
    SafeRansomwareApp --> KeyVault
    SafeRansomwareApp --> UserManager
    SafeRansomwareApp --> ReportGenerator
    SafeRansomwareApp --> ControlPanelService
    SafeEncryptor --> KeyVault
    SafeDecryptor --> KeyVault
```

## Database ER Diagram

```mermaid
erDiagram
    USERS {
        int id PK
        text username UK
        text password_hash
        text role
        text created_at
    }
    LOGS {
        int id PK
        text action
        text filename
        text timestamp
        text username
        text details
    }
    STATISTICS {
        int id PK
        text run_id
        int scanned_files
        int encrypted_files
        int decrypted_files
        real encryption_time
        real decryption_time
        real success_rate
        text most_file_type
        text timestamp
        text username
    }
    KEYS {
        int id PK
        text key_identifier UK
        text creation_time
        text status
        text encrypted_key_path
        text metadata_json
        text username
    }
    FILE_RECORDS {
        int id PK
        text key_identifier FK
        text original_rel_path
        text encrypted_rel_path
        text file_hash
        int original_size
        real original_mtime
        int original_mode
        text file_type
        text status
        text encrypted_at
        text decrypted_at
        text error
    }
    KEYS ||--o{ FILE_RECORDS : tracks
```
