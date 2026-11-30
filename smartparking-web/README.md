# Smart Parking S5 web application

The React client contains provider inventory management, driver vehicle and reservation views, and a geometry-only live occupancy card. It uses the backend JWT for protected operations and reads the public occupancy index anonymously.

From this directory, use Node 24 and the committed lockfile:

```bash
npm ci
VITE_API_BASE_URL=http://localhost:5015/api npm run dev
npm run lint
npm run build
```

Run the API and edge first. The full project includes an example camera calibration, a source-only deployment archive and a Windows startup helper. [Windows setup](../docs/WINDOWS_DEMO.md), [full demonstration](../docs/DEMONSTRATION.md), [API routes](../docs/API.md)
