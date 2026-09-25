# Graph Report - opnp4nb  (2026-09-25)

## Corpus Check
- Corpus is ~22,912 words - fits in a single context window. You may not need a graph.

## Summary
- 761 nodes · 2230 edges · 34 communities (22 shown, 12 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 179 edges (avg confidence: 0.93)
- Token cost: 53,626 input · 0 output

## Community Hubs (Navigation)
- API Routers & Auth Deps
- App Bootstrap & Core Imports
- PnP Work Rendering & Device CRUD
- Base CRUD Helpers & Messages
- Config Files, Exceptions & NetBox Adapter
- Inventory Port & Device/Site Routers
- App Configuration & Startup
- SQLAlchemy Database Models
- User Auth & Role Management
- Log Files & System Info
- Core Pydantic API Schemas
- PnP Work Response Handlers
- PnP Response Base Model & UDI Parsing
- PnP Model Validators
- PnP Topology & Stack Models
- Data Parsing Helpers
- JWT Token Models & Decoding
- PnP Example Data & Docs
- Exec Result Handling
- Config File Schemas
- Login & User Creation
- Standard API Response Schemas
- Exec Result Schema
- Config File Schema
- Work Parameter: Device Info
- Work Parameter: Image
- Work Parameter: NetBox Config
- Work Parameter: Default Config
- Work Parameter: Exec
- Work Parameter: Reload
- Work Parameter: File Transfer
- Work Parameter: Topology

## God Nodes (most connected - your core abstractions)
1. `MSG` - 86 edges
2. `print()` - 55 edges
3. `authenticate_user()` - 54 edges
4. `get_db()` - 54 edges
5. `NotFoundError` - 39 edges
6. `WorkContext` - 36 edges
7. `BaseModelConfig` - 33 edges
8. `InventoryPort` - 32 edges
9. `DetailReturn` - 25 edges
10. `PnpWorkRequest` - 24 edges

## Surprising Connections (you probably didn't know these)
- `decode_token()` --uses--> `MSG`  [INFERRED]
  authenticate.py → messages.py
- `authenticate_user()` --uses--> `MSG`  [INFERRED]
  authenticate.py → messages.py
- `_check_size()` --uses--> `MSG`  [INFERRED]
  crud/config_file.py → messages.py
- `get_config_db()` --uses--> `MSG`  [INFERRED]
  crud/config_file.py → messages.py
- `create_config()` --uses--> `MSG`  [INFERRED]
  crud/config_file.py → messages.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Cisco PnP Protocol Example Data Set (opnp4nb)** — backend_opnp4nb_example_data_response_backoff_response_backoff_response, backend_opnp4nb_example_data_response_dev_info_c9800cl_device_info_response, backend_opnp4nb_example_data_response_image_install_success_image_install_response, backend_opnp4nb_example_data_servicelog_text_pnp_bk_util_log, backend_opnp4nb_example_data_cisco_pnp_protocol [INFERRED 0.80]
- **PnP Session for Cisco C9800-CL-K9 Device** — backend_opnp4nb_example_data_response_backoff_response_backoff_response, backend_opnp4nb_example_data_response_dev_info_c9800cl_device_info_response, backend_opnp4nb_example_data_response_dev_info_c9800cl_c9800_cl_device [INFERRED 0.85]

## Communities (34 total, 12 thin omitted)

### Community 0 - "API Routers & Auth Deps"
Cohesion: 0.06
Nodes (90): authenticate_user(), AsyncSession, Request, PnpPacketType, PnpWork, fix_lost_devices(), add_log(), get_last_logs() (+82 more)

### Community 1 - "App Bootstrap & Core Imports"
Cohesion: 0.08
Nodes (55): abc, AsyncEngine, cachetools, PnpWorkStatus, UserType, contextlib, attach_work_to_role(), create_or_update_role() (+47 more)

### Community 2 - "PnP Work Rendering & Device CRUD"
Cohesion: 0.07
Nodes (72): add_device(), create_device_if_needed(), delete_device(), delete_devices(), exists_device(), exists_device_byUDI(), get_all_devices(), get_devices_for_siteSlug() (+64 more)

### Community 3 - "Base CRUD Helpers & Messages"
Cohesion: 0.05
Nodes (71): load_entra_signing_key(), validates the token using the key! Returns a Pydantic structure, Load signing keys from Entra-AD. PyJWKCLient can be global!, verify_signature(), get_device(), get_device_byUDI(), get_role(), get_site() (+63 more)

### Community 4 - "Config Files, Exceptions & NetBox Adapter"
Cohesion: 0.07
Nodes (42): AsyncNetboxCustom, _check_size(), create_config(), delete_config(), exists_config_name(), get_all_configs(), get_config(), get_config_db() (+34 more)

### Community 5 - "Inventory Port & Device/Site Routers"
Cohesion: 0.06
Nodes (43): exists_device_byUUID(), get_all_model_types(), UUID, Checks if an device/device exists in the database using the UUID, get_inventory_adapter(), Request, DeviceType, AsyncSession (+35 more)

### Community 6 - "App Configuration & Startup"
Cohesion: 0.06
Nodes (35): BaseSettings, build_database_url(), Cache, check_config_or_exit(), _check_http_url(), _check_port(), _check_sqlalchemy_url(), create_directories() (+27 more)

### Community 7 - "SQLAlchemy Database Models"
Cohesion: 0.06
Nodes (14): ConfigFile, Device, DeviceLog, ExecResult, Any, Return the list of sites as list of slug strings, Logs user actions like clicking a button or executing a task, Logs user actions like clicking a button or executing a task (+6 more)

### Community 8 - "User Auth & Role Management"
Cohesion: 0.09
Nodes (30): UserRoles, create_entra_user(), create_local_user(), delete_user(), get_all_users(), get_me(), login_user(), AsyncSession (+22 more)

### Community 9 - "Log Files & System Info"
Cohesion: 0.15
Nodes (26): fastapi_responses, FileResponse, get_log_directory_list(), Any, Path, input: path with the log file direcotry. return: list of filelistEntry Objects…, test_file_loader(), json (+18 more)

### Community 10 - "Core Pydantic API Schemas"
Cohesion: 0.12
Nodes (25): PnpTopologyLocal, BaseModelConfig, Device, DeviceLog, Parameters needed for backoff work, Parameters needed for bye work, Parameters needed for terminate work, Parameters needed for topology work (+17 more)

### Community 11 - "PnP Work Response Handlers"
Cohesion: 0.18
Nodes (16): collections_abc, add_log_device_id(), Is ab bit faster to log, PnpFaultResponse, PnpImageResponse, PnpReloadResponse, PnpTopologyResponse, No further fields required (+8 more)

### Community 12 - "PnP Response Base Model & UDI Parsing"
Cohesion: 0.23
Nodes (5): parse_udi(), Returns a valid string or raises an WrongValueError Exception, PnpConfigResponse, PnpResponse, computed_field

### Community 13 - "PnP Model Validators"
Cohesion: 0.22
Nodes (5): model_validator, PnpDeviceInfoResponse, PnpStackInfo, Any, field_validator

### Community 14 - "PnP Topology & Stack Models"
Cohesion: 0.24
Nodes (8): parse_udi_or_none(), Returns a valid string or None if UDI parsing failed, PnpErrorInfo, PnpProfile, PnpStackMember, PnpTopologyElement, PnpTopologyRemote, BaseModel

### Community 15 - "Data Parsing Helpers"
Cohesion: 0.20
Nodes (10): _cut_message(), _ensure_list(), _first_or_self(), parse_service_log(), Any, Ensures that value is a list! If value == None an empty list is returend, Kürzt einen String auf max_length Zeichen und hängt '...' an, falls er…, Parses a service log string like: PNP-BK-UTIL (2): status=[PnP Running Config… (+2 more)

### Community 16 - "JWT Token Models & Decoding"
Cohesion: 0.29
Nodes (9): decode_token(), Checks if we have a valid token, but do not check signature. Decode the token.…, JWKSKey, JWKSKeyList, JWTHeaderEntra, JWTHeaderLocal, JWTTokenBase, BaseModel (+1 more)

### Community 17 - "PnP Example Data & Docs"
Cohesion: 0.31
Nodes (10): Cisco PnP (Plug-and-Play) Protocol, PnP Backoff Response Example, Cisco C9800-CL-K9 Device (SN REMOVED_SECRET_4), PnP Device-Info Response Example (C9800-CL), PnP Image-Install Response Example, PnpImageResponse (data structure), Cisco WS-C2960CX-8PC-L Device (SN REMOVED_SECRET_28), Config Download API Endpoint (/api/v1/download/config/uuid/{uuid}) (+2 more)

### Community 18 - "Exec Result Handling"
Cohesion: 0.25
Nodes (8): add_exec_result(), get_exec_results(), AsyncSession, Device, ExecResult, Add new line to the result table which was received from a cisco device, PnpExecResponse, handle_exec()

### Community 19 - "Config File Schemas"
Cohesion: 0.22
Nodes (8): ConfigJson, DeviceConfig, NewConfigFile, BaseModel, Body of PUT /config/{id} - the editor always sends the whole resource back, so…, Docstring for ConfigJson: Downloaded by main.html to configure the client., Contains a Cisco config file line by line., UpdateConfigFile

### Community 20 - "Login & User Creation"
Cohesion: 0.25
Nodes (8): LoginToken, LoginUser, NewUser, put_login_local_user(), AsyncSession, Depends, put, Response

### Community 21 - "Standard API Response Schemas"
Cohesion: 0.40
Nodes (5): Any, This class is a standard return for many functions to have a standard way., Builds a Detail Return model for good readability., return_message(), Standard

## Knowledge Gaps
- **14 isolated node(s):** `PNP`, `AUTH`, `DEVICE`, `SITE`, `USER` (+9 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 247 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MSG` connect `Base CRUD Helpers & Messages` to `API Routers & Auth Deps`, `App Bootstrap & Core Imports`, `PnP Work Rendering & Device CRUD`, `Config Files, Exceptions & NetBox Adapter`, `Inventory Port & Device/Site Routers`, `User Auth & Role Management`, `Log Files & System Info`, `PnP Work Response Handlers`, `PnP Response Base Model & UDI Parsing`, `PnP Topology & Stack Models`, `JWT Token Models & Decoding`, `Login & User Creation`?**
  _High betweenness centrality (0.152) - this node is a cross-community bridge._
- **Why does `print()` connect `Base CRUD Helpers & Messages` to `App Bootstrap & Core Imports`, `PnP Work Rendering & Device CRUD`, `Config Files, Exceptions & NetBox Adapter`, `App Configuration & Startup`, `User Auth & Role Management`, `Log Files & System Info`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._
- **Why does `InventoryPort` connect `Inventory Port & Device/Site Routers` to `API Routers & Auth Deps`, `App Bootstrap & Core Imports`, `PnP Work Rendering & Device CRUD`, `Config Files, Exceptions & NetBox Adapter`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Are the 57 inferred relationships involving `MSG` (e.g. with `authenticate_user()` and `decode_token()`) actually correct?**
  _`MSG` has 57 INFERRED edges - model-reasoned connections that need verification._
- **Are the 7 inferred relationships involving `NotFoundError` (e.g. with `create_device_if_needed()` and `login_user()`) actually correct?**
  _`NotFoundError` has 7 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PNP`, `AUTH`, `DEVICE` to the rest of the system?**
  _14 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `API Routers & Auth Deps` be split into smaller, more focused modules?**
  _Cohesion score 0.05885225885225885 - nodes in this community are weakly interconnected._