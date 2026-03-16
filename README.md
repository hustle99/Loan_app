# Intelligent Credit Risk Assessment System

## Overview
This project is a production-oriented loan default prediction platform for banks, NBFCs, analysts, and internal risk teams. It combines a FastAPI backend, PostgreSQL persistence, an interpretable machine learning pipeline, and a pure HTML/CSS/JavaScript frontend to deliver explainable loan decisions with user, admin, and reporting workflows.

Business value:
- Speeds up underwriting with instant decisions.
- Improves consistency through data-driven scoring.
- Gives transparent explanations through SHAP and business tips.
- Supports auditability, reporting, and admin intervention.

## Features
1. Landing page with conversion-focused banking UI.
2. Sticky public navbar.
3. Responsive hero section.
4. Call-to-action buttons for onboarding.
5. Six feature cards.
6. How-it-works walkthrough.
7. KPI statistics bar.
8. Footer with quick links.
9. User registration.
10. Login with JWT authentication.
11. Remember-me support.
12. Password visibility toggle.
13. Password strength indicator.
14. Input-level validation.
15. Protected routes on frontend.
16. Token persistence in localStorage.
17. Token clearing on logout.
18. Profile fetch endpoint.
19. Profile update endpoint.
20. Password change endpoint.
21. Seeded admin account.
22. Seeded standard user account.
23. Role-aware UI controls.
24. Admin-only page visibility.
25. Dashboard sidebar layout.
26. Mobile hamburger navigation.
27. Topbar notifications control.
28. User avatar initials rendering.
29. Stats cards on dashboard.
30. Monthly applications line chart.
31. Risk distribution pie chart.
32. Recent applications table.
33. Notification list.
34. Multi-step loan form.
35. Progress bar updates.
36. EMI auto calculation.
37. Full-screen loading overlay.
38. Loan submission to prediction API.
39. Stored prediction result state.
40. Results decision banner.
41. Animated credit score gauge.
42. SHAP factor chart.
43. Improvement tips list.
44. What-if simulator sliders.
45. What-if recalculation API.
46. Downloadable PDF result summary.
47. Loan history filters.
48. Date-range filtering.
49. Search filtering.
50. Client-side pagination.
51. View-details modal.
52. Delete application action.
53. Excel export endpoint.
54. CSV export endpoint.
55. Profile statistics card.
56. Danger zone account deletion.
57. Admin stats cards.
58. User management table.
59. Activate/deactivate users.
60. Role change from admin panel.
61. Delete user from admin panel.
62. Global applications table.
63. Manual decision override.
64. Model performance endpoint.
65. Retrain model endpoint.
66. Training status feedback.
67. Audit logs table.
68. Reports page summary cards.
69. Monthly reports chart.
70. Risk pie report chart.
71. Income vs approval scatter chart.
72. Age-group bar analysis.
73. Default-rate trend chart.
74. Report export PDF endpoint.
75. Report export Excel endpoint.
76. Health endpoint.
77. Notification listing endpoint.
78. Notification mark-as-read endpoint.
79. Notification delete endpoint.
80. SQLAlchemy ORM models.
81. PostgreSQL-ready database configuration.
82. Environment-driven settings.
83. CORS configuration.
84. Bcrypt password hashing.
85. OAuth2 bearer dependency.
86. JWT token generation.
87. JWT token validation.
88. Pydantic request validation.
89. Pydantic response schemas.
90. Numeric feature engineering.
91. Missing value imputation.
92. Categorical label encoding.
93. Standard scaling.
94. SMOTE balancing.
95. Logistic regression baseline.
96. Random forest baseline.
97. XGBoost model training.
98. AUC-ROC evaluation.
99. Persisted model artifacts.
100. SHAP explainability service.
101. Business-rule fallback predictor.
102. Credit score conversion.
103. Risk-tier mapping.
104. Interest-rate mapping.
105. Improvement tip generation.
106. Audit log creation helper.
107. App-wide toast notifications.
108. Modal component helpers.
109. Loading state helpers.
110. Reusable formatting helpers.
111. Responsive data tables.
112. Word-friendly project documentation file.
113. Setup guide for another machine.
114. Notebook stubs for EDA, cleaning, and training workflows.

## Tech Stack
| Layer | Technology | Purpose |
| --- | --- | --- |
| Frontend | HTML5, CSS3, Vanilla JavaScript | UI and client logic |
| Charts | Chart.js CDN | Dashboard and report visualizations |
| Icons | Font Awesome 6 CDN | UI iconography |
| Fonts | Google Fonts Inter | Typography |
| HTTP | Fetch API | Backend communication |
| Backend | FastAPI | REST API server |
| ORM | SQLAlchemy | Database access |
| Database | PostgreSQL | Persistent storage |
| Auth | JWT + bcrypt/passlib | Secure authentication |
| ML | XGBoost, scikit-learn, imbalanced-learn | Risk model training |
| Explainability | SHAP | Feature attribution |
| Export | openpyxl, reportlab | Excel and PDF generation |

## Project Structure
```text
Loan-App-2/
|-- README.md
|-- HOWTO.md
|-- PROJECT_DOCUMENTATION.md
|-- .gitignore
|-- backend/
|-- frontend/
|-- notebooks/
`-- data/
```

## Quick Start
```powershell
cd F:\Loan-App-2
powershell -ExecutionPolicy Bypass -File .\run-app.ps1
```

Open `http://127.0.0.1:5500` in a browser after startup completes.

Local demo note:
- The project now defaults to SQLite for local runs, so PostgreSQL is not required for the first demo.
- The SQLite database file will be created automatically at `backend/loan_app.db`.
- The backend startup port is `8002` and the frontend static server port is `5500`.

## Default Login
- Admin: `admin@loanapp.com` / `Admin@123`
- Loan Officer: `officer@loanapp.com` / `Officer@123`
- User: `rahul.sharma@gmail.com` / `User@123`

## Automated Test
Run the smoke test after startup:

```powershell
.\.venv\Scripts\python.exe .\smoke_test.py --base-url http://127.0.0.1:8002
```

Word-document-ready snippets are available in `WORD_SNIPPETS.md`.

## Screenshot Capture
Generate a screenshot pack for public pages plus user, admin, and loan-officer workflows:

```powershell
powershell -ExecutionPolicy Bypass -File .\capture-workflow.ps1 -StartApp
```

The generated images and manifest are written to `artifacts/screenshots/`.

## ML Performance
| Model | Purpose | Expected AUC |
| --- | --- | --- |
| Logistic Regression | Transparent baseline | 0.70 to 0.74 |
| Random Forest | Non-linear ensemble baseline | 0.73 to 0.77 |
| XGBoost | Production model | 0.78 to 0.85 |

## Contributing
1. Fork or clone the repository.
2. Create a feature branch.
3. Keep frontend framework-free and API-compatible.
4. Add verification notes for behavior changes.
5. Open a pull request with screenshots and API notes.

## License
MIT
