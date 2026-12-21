# AgentFlow AI Frontend

React + TypeScript + Vite + Tailwind CSS dashboard for AgentFlow AI.

## Local Development

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

## Testing & Build

```bash
npm test
npm run build
```

## Vercel Deployment

Set `VITE_API_BASE_URL` in Vercel Project Settings to your Render backend URL. SPA rewrites are configured in `vercel.json`.
