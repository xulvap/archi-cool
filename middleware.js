// Vercel Edge Middleware — HTTP Basic Auth in front of the whole static site.
// Runs before any file is served, unlike the old client-side JS password gate
// (index.html's #access-gate) which just hides content with CSS — the password
// was sitting in plain text in the page source for anyone to read. This is a
// real barrier: the browser won't even receive a response body without valid
// credentials.
//
// Credentials come from Vercel project environment variables (BASIC_AUTH_USER /
// BASIC_AUTH_PASS), never committed to the repo. Set them in the Vercel
// dashboard under Project Settings → Environment Variables.
export default function middleware(request) {
  const authHeader = request.headers.get("authorization");

  if (authHeader) {
    const [scheme, encoded] = authHeader.split(" ");
    if (scheme === "Basic" && encoded) {
      const [user, pass] = atob(encoded).split(":");
      if (user === process.env.BASIC_AUTH_USER && pass === process.env.BASIC_AUTH_PASS) {
        return;
      }
    }
  }

  return new Response("Authentication required.", {
    status: 401,
    headers: { "WWW-Authenticate": 'Basic realm="archi.cool"' },
  });
}
