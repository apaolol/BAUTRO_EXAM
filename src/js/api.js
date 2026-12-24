const apiBase = "http://127.0.0.1:8000/api";
const sessionKey = "bautrobook-token";

function requireSession() {
    if (sessionStorage.getItem(sessionKey)) return true;
    location.replace("login.html");
    return false;
}

async function api(path, { method = "GET", data, publicRequest = false } = {}) {
    const headers = {};
    const token = sessionStorage.getItem(sessionKey);
    if (!publicRequest && token) headers.Authorization = "Bearer " + token;
    if (data !== undefined) headers["Content-Type"] = "application/json";

    let response;
    try {
        response = await fetch(apiBase + path, {
            method, headers, cache: "no-store",
            body: data === undefined ? undefined : JSON.stringify(data),
        });
    } catch {
        throw new Error("Could not reach BautroBook. Check that FastAPI is running on port 8000.");
    }

    if (response.status === 204) return;
    const result = await response.json().catch(() => ({}));
    if (response.ok) return result;
    if (response.status === 401 && !publicRequest) {
        sessionStorage.removeItem(sessionKey);
        location.replace("login.html?expired=1");
        throw new Error();
    }

    const detail = result.detail;
    const message = Array.isArray(detail)
        ? detail.map(({ loc, msg }) => loc.at(-1) + ": " + msg).join("\n")
        : detail;
    const error = new Error(message || "The request could not be completed.");
    error.status = response.status;
    throw error;
}

async function signIn(username, password) {
    const { access_token } = await api("/auth/login", {
        method: "POST", data: { username, password }, publicRequest: true,
    });
    sessionStorage.setItem(sessionKey, access_token);
}

function reportError(error) {
    if (error.message) alert(error.message);
}

function localImage(value) {
    return typeof value === "string" && /^\/assets\/[a-z0-9-]+\.(jpg|png)$/i.test(value) ? value : "";
}

const profileFields = {
    full_name: "name", username: "username", bio: "bio", about: "about", interests: "interests",
};

function showProfile(profile) {
    for (const [field, id] of Object.entries(profileFields)) {
        document.getElementById(id).textContent = field === "username"
            ? "@" + profile.username
            : profile[field] || "—";
    }
    const avatar = localImage(profile.avatar_url);
    if (avatar) document.querySelector("#box2 > img").src = avatar;
}

window.addEventListener("pageshow", (event) => {
    if (event.persisted && document.body.hasAttribute("data-protected")) requireSession();
});
