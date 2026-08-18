# 📜 Changelog

All notable changes to the **FarmLine AI** project are documented in this file.

---

## [1.1.0] — 2026-08-18

### 🚀 Added
- **Machine Learning Recommendation Engine**: Integrated Random Forest and Decision Tree models (`crop_recommendation_rf.pkl`, `plantation_day_tree.pkl`, `harvest_days_tree.pkl`).
- **MCP Prediction Tools**: Registered `crop_recommendation_tool`, `plantation_day_tool`, and `harvest_days_tool` in `MCPToolServer`.
- **Standalone Direct Predictor UI (`/predictor`)**: Added multi-tab direct prediction page with profile auto-fill support.
- **Farmer Dashboard Modals (`/dashboard`)**: Added interactive modals for updating Soil Type, Nitrogen (N), Phosphorus (P), Potassium (K), Rainfall, Temperature, Humidity, and Location.
- **Interactive Form Gate**: Added parameter form interception to `HITLGate` for missing prediction query inputs.

### 🛠️ Fixed & Improved
- **Auth Endpoint Resilience**: Added automatic database table initialization fallback to `/auth/register` and `/auth/login`.
- **Context Manager Reliability**: Wrapped `FarmerContextManager.build_full_context` with clean `try...except` and `db.rollback()` handling.
- **Suggestion History Safety**: Added farmer existence verification before saving suggestion history records to prevent foreign key violations.
