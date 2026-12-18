MAI BALL ONLINE JUDGING V1.1 — FREE PLAN
1. Extract ZIP and upload all five files to the root of existing Retro GitHub repository, replacing old versions. Commit changes.
2. Cancel old Render payment dialog. Create or retry Blueprint for Retro/main; default render.yaml path.
3. Confirm both web service and PostgreSQL show Free and no paid disk. If payment is still requested, stop; Render may require account verification.
4. Set HOST_PIN and JUDGE_CODE to different private codes. Deploy and wait for Live status.
5. Open HTTPS service URL, log in as host, open projector view and share judge code privately.
6. Test two phones with mobile data before real judging (use a separate test deployment or have test judges complete all nine scorecards; no reset feature). All registered judges must complete nine scorecards before reveal. Lock then reveal. Export CSV immediately after event.
Free database is temporary; check expiry in Render and export before expiry. Free web service may sleep when idle; allow startup time. No local Python required. No migration of old SQLite scores included.
Ties: overall then lip sync then stage presence; remaining ties and costume ties displayed jointly.
Verification: Python and JavaScript syntax checks passed. Live PostgreSQL and Flask integration not tested in this environment.
