# UC Smart Service Planner

Independent, publicly testable AI-native MVP for Urban Company 90-day repeat booking research. It tests whether contextual service discovery and timing guidance improves customer consideration of UC for subsequent needs.

## Features

Customer context form (previous UC service, upcoming needs, event, preferred timing, and existing provider). Gemini generates 0–3 relevant illustrative service suggestions, reasoning, conditions to check, and credible alternative/no-booking paths. User exports the plan and genuine test feedback. No fake AI output if the API fails.

## Boundaries

Not affiliated with Urban Company. No login, scraping, live pricing/inventory, bookings, professional messaging, push notifications, payments, discounts, subscriptions, loyalty or changes to professionals. The prototype cannot measure actual 90-day completed bookings.

## Deploy

Deploy this public repository on Streamlit Community Cloud using main branch and app.py. Add GEMINI_API_KEY to the app Secrets settings (never to GitHub). Verify a live plan before submitting the link.

Local: pip install -r requirements.txt; streamlit run app.py

## Data, AI and safety

Input is sent to Gemini; do not enter personally identifiable, medical or account data. No database is used, but provider retention terms still apply. Service catalogue is illustrative and should be checked against current official UC listings. Structured JSON and known service IDs are validated, but factual correctness requires human testing. The two-calls-per-session limit is not a global quota safeguard; monitor API use and configure provider-side quotas.

## Experiment

Conduct at least three real MVP user tests, collecting relevance score, genuinely newly considered categories, intent to check UC, next stated action, incorrect or unnecessary suggestions, and verbatim feedback. These are leading indicators only, not the actual 90-day repeat booking metric. The source research is a small non-representative public-feedback sample and six qualitative customer interviews.
