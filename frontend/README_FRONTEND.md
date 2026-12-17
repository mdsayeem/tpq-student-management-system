# TPQ Darussalam Palangki - Frontend redesign

This folder was reconstructed from the provided `frontend_source.txt` and restyled using the screenshots in `Sarah Punya.docx`. It preserves the original React routes, API client, authentication and server contracts. No backend or database files are included.

## Run locally

```powershell
npm install
$env:VITE_API_BASE_URL = 'https://YOUR-RENDER-SERVICE.onrender.com'
npm run dev
```

Or create `frontend/.env.local` with `VITE_API_BASE_URL=https://YOUR-RENDER-SERVICE.onrender.com` (do not commit secrets).

## Production

Keep the existing Vercel environment variable `VITE_API_BASE_URL` and Root Directory `frontend`. Run `npm run build` before pushing.

## Design scope

The reference document depicts additional workflows such as self-registration, forgot password, classes/groups and worship practice. These were **not** added because the supplied backend contract does not establish their endpoints. The login remains email/password, not username. All existing roles and screens are retained.

Note: this text export did not include binary assets or lockfile; run `npm install` to regenerate a lockfile if needed.
