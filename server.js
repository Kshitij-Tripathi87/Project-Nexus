import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { open, repos, envs } from "./domain.js";
const store = open(process.env.NEXUS_DB);
const port = Number(process.env.PORT || 4173);
createServer(async (req, res) => {
  const send = (data, code = 200) => {
    res.writeHead(code, {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
    });
    res.end(JSON.stringify(data));
  };
  if (req.headers.host !== "127.0.0.1:" + port)
    return send("Invalid host", 403);
  const path = req.url;
  try {
    if (req.method === "POST") {
      if (
        req.headers.origin !== "http://" + req.headers.host ||
        req.headers["content-type"] !== "application/json"
      )
        return send("Invalid request", 403);
      let body = "";
      for await (const chunk of req.setEncoding("utf8")) {
        body += chunk;
        if (body.length > 2048) return send("Too large", 413);
      }
      if (path === "/api/create") return send(store.create(JSON.parse(body)));
      if (path === "/api/change") return send(store.change(JSON.parse(body)));
    }
    if (req.method !== "GET") return send("Unsupported", 405);
    if (path === "/api") return send({ missions: store.list(), repos, envs });
    if (/^\/api\/\d+$/.test(path))
      return send(store.events(Number(path.slice(5))));
    if (path === "/" || /^\/assets\/[\w.-]+\.(css|js)$/.test(path)) {
      const file = await readFile(
        "dist" + (path === "/" ? "/index.html" : path),
      );
      res.setHeader(
        "Content-Type",
        path === "/"
          ? "text/html"
          : path.endsWith(".css")
            ? "text/css"
            : "text/javascript",
      );
      return res.end(file);
    }
    send("Missing", 404);
  } catch (e) {
    send(e.message, 409);
  }
}).listen(port, "127.0.0.1", () => console.log("http://127.0.0.1:" + port));
