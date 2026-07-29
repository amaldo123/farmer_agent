# FarmLine System - Execution Classification & Use Case Matrix

This document defines the complete classification of **FarmLine Platform Use Cases**, dividing all system operations into **Strictly Human-Only Executable** actions versus **AI Agent Executable** actions.

---

## 📊 Use Case Classification Matrix

```
+---------------------------------------------------------------------------------------------------+
|                                  USE CASE EXECUTION CLASSIFICATION                                |
+---------------------------------------------------------------------------------------------------+
| 🔒 CATEGORY 1: STRICTLY HUMAN-ONLY EXECUTABLE ACTIONS                                              |
|    - Account Registration (POST /auth/register)                                                   |
|    - Password Login & Authentication (POST /auth/login)                                           |
|    - Token Refreshing (POST /auth/refresh)                                                        |
|    - Password Reset & Credential Management                                                       |
|    - Session Logout                                                                               |
+---------------------------------------------------------------------------------------------------+
| 🤖 CATEGORY 2: AI AGENT EXECUTABLE ACTIONS (Autonomous & Multi-Loop Pipeline)                    |
|    [Standard Execution]                                                                           |
|    - Add Field Crop (add_crop)                                                                    |
|    - Update Crop Growth Stage / Area (update_crop)                                                |
|    - List Active Field Crops (get_crop_list)                                                      |
|    - Log Harvest Yield History (add_crop_history)                                                 |
|    - Get Yield History List (get_crop_history_list)                                               |
|    - Fetch Weather Forecast (get_weather_forecast)                                                |
|    - Retrieve Agronomic Advice (get_crop_advice)                                                  |
|                                                                                                   |
|    [Cautious High-Impact Actions -> Triggers Descriptive HITL Approval Modal]                      |
|    - Delete Crop Record (delete_crop)                                                             |
|    - Update Soil Profile (update_soil_info)                                                       |
|    - Update Farm Field Location (update_location_info)                                            |
|                                                                                                   |
|    [Ambiguous / Incomplete Arguments -> Triggers Extra Information Modal]                         |
|    - Missing Crop Name / Size / Location parameters (Requires interactive user entry)             |
+---------------------------------------------------------------------------------------------------+
```

---

## 🔒 1. Category 1: Strictly Human-Only Executable Actions

These actions involve security credentials, authentication tokens, or personal account registration. For security reasons, **the AI Agent cannot execute these actions directly**. The user must perform these explicitly via the web UI portals.

### 1.1 Account Registration
- **Executor**: Human Farmer
- **Endpoint**: `POST /auth/register`
- **UI Location**: `/login` (Register Tab)
- **Description**: Creates a new farmer account with hashed password and initial profile metadata.

### 1.2 Password Authentication & Login
- **Executor**: Human Farmer
- **Endpoint**: `POST /auth/login`
- **UI Location**: `/login` (Login Tab)
- **Description**: Authenticates farmer credentials and receives JWT access and refresh tokens.

### 1.3 Token Refresh & Logout
- **Executor**: Human Farmer
- **Endpoint**: `POST /auth/refresh`
- **Description**: Renews an expired access token or invalidates local session tokens.

---

## 🤖 2. Category 2: AI Agent Executable Actions

These actions can be triggered by natural language prompts to the AI Agent (e.g. *"Add a 2.5 ha Teff crop, update Maize to Flowering, and list my active crops"*). The agent decomposes single or multi-action prompts into sequential execution steps.

### 2.1 Active Crop Management Tools

| Tool Name | Action Type | Safety Gate Policy | Description |
|---|---|---|---|
| `add_crop` | Create | Autonomous | Adds a new field crop record (`crop_name`, `land_size`, `growth_stage`, `planting_date`). |
| `update_crop` | Update | Autonomous | Updates existing crop attributes (e.g., growth stage to *Flowering* or land size). |
| `delete_crop` | Delete | ⚠️ **Descriptive HITL Approval** | Permanently deletes a crop record. Triggers explicit confirmation prompt detailing crop name, ID, and size. |
| `get_crop_list` | Read | Autonomous | Retrieves all active crops registered for the farmer. |

### 2.2 Soil & Location Management Tools

| Tool Name | Action Type | Safety Gate Policy | Description |
|---|---|---|---|
| `update_soil_info` | Update | ⚠️ **Descriptive HITL Approval** | Modifies soil attributes (soil type, pH level, moisture level). |
| `update_location_info` | Update | ⚠️ **Descriptive HITL Approval** | Updates farm geographic coordinates, region, and city/woreda. |

### 2.3 Harvest Yield & Agricultural Intelligence Tools

| Tool Name | Action Type | Safety Gate Policy | Description |
|---|---|---|---|
| `add_crop_history` | Create | Autonomous | Archives seasonal harvest yield results (`crop_name`, `season_year`, `yield_outcome`). |
| `get_crop_history_list` | Read | Autonomous | Retrieves historical harvest yield logs. |
| `get_weather_forecast` | Read | Autonomous | Fetches current weather and temperature for a target city. |
| `get_soil_analysis` | Read | Autonomous | Retrieves field soil composition and pH analysis. |
| `get_crop_advice` | Read | Autonomous | Returns agronomic management recommendations. |

---

## 🔄 3. Multi-Loop Execution & Extra Information Workflows

### 3.1 Multi-Loop Execution in a Single Prompt
- **User Prompt Example**: *"Add 2 hectares of Teff, update Maize to Flowering, and show my active crops."*
- **Pipeline Execution**:
  1. **Planner Agent** parses 3 distinct steps:
     - Step 1: `add_crop` (`crop_name`: "Teff", `land_size`: 2.0)
     - Step 2: `update_crop` (`crop_name`: "Maize", `growth_stage`: "Flowering")
     - Step 3: `get_crop_list` ({})
  2. **Executor Service** executes Step 1 $\rightarrow$ Step 2 $\rightarrow$ Step 3 in a single pass.
  3. **Agent Orchestrator** synthesizes the results of all 3 steps into a unified response.

### 3.2 Descriptive HITL Approval Interception
- **Trigger**: Modifying / destructive actions (`delete_crop`, `update_location_info`, `update_soil_info`) or low confidence ($C < 0.75$).
- **Descriptive Confirmation Message**:
  > *"CONFIRMATION REQUIRED: You requested to DELETE crop record 'Teff' (ID: 3, Land Size: 2.5 Hectares). This action cannot be undone. Do you approve this deletion?"*
- **Execution**: On clicking **Approve & Execute**, the pipeline immediately executes the action.

### 3.3 Interactive Extra Information Modal
- **Trigger**: Missing required parameters (e.g. user says *"Add a crop"* without specifying crop name or hectares).
- **Behavior**:
  1. The system identifies missing parameters (`missing_params: ["crop_name", "land_size"]`).
  2. Opens an interactive **Extra Information Modal** on the web UI (`index.html`).
  3. User enters missing inputs $\rightarrow$ submits $\rightarrow$ pipeline resumes with complete arguments.
