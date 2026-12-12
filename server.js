import express from "express";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = Number(process.env.PORT) || 3000;
const HOST = "0.0.0.0";

// Mirror netlify.toml headers for PDF reports and MP4 demo video
app.use("/reports", (req, res, next) => {
  if (req.path.toLowerCase().endsWith(".pdf")) {
    res.setHeader("Content-Type", "application/pdf");
    res.setHeader("Content-Disposition", "inline");
  }
  next();
});

app.use("/demo", (req, res, next) => {
  if (req.path.toLowerCase().endsWith(".mp4")) {
    res.setHeader("Content-Type", "video/mp4");
  }
  next();
});

// Serve the interactive Power BI preview dashboard at the root URL (matching netlify.toml)
app.get("/", (_req, res) => {
  res.sendFile(path.join(__dirname, "dashboard_preview", "index.html"));
});

// Serve static assets from repository root
app.use(express.static(__dirname));

app.listen(PORT, HOST, () => {
  console.log(`Server listening on http://${HOST}:${PORT}`);
});
