# Node.js Environment Plan

## 1. Version Strategy

- **Installed**: Node.js `v25.2.1`, npm `11.21.1` (CI uses Node `20`).
- **Frontend (`apps/frontend/`)**: Next.js `^15.3.3`, React `^19.0.0`, TypeScript `^5.7.3`. Uses `package-lock.json`.
- **Marketing (`apps/marketing/`)**: Next.js `^15.3.3`, React `^19.0.0`, TypeScript `^5.7.3`. Uses `package-lock.json`.

## 2. Installation & Memory Management

- Install with `npm ci` inside `apps/frontend` and `apps/marketing` to honor lockfiles.
- On an **8 GB RAM** machine, avoid running `apps/frontend` and `apps/marketing` dev servers or Next.js builds simultaneously. Run `lint`, `typecheck`, `test`, and `build` sequentially.
