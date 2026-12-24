const loginButton = document.querySelector("#box1 button");

async function clickButton(username, password) {
    if (loginButton.disabled) return;
    if (!username.trim() || !password) {
        alert("Enter your username and password.");
        return;
    }
    loginButton.disabled = true;
    try {
        await signIn(username, password);
        location.replace("feed.html");
    } catch (error) {
        reportError(error);
    } finally {
        loginButton.disabled = false;
    }
}

document.querySelector("#box1").addEventListener("keydown", (event) => {
    if (event.key === "Enter" && event.target.matches("input")) {
        event.preventDefault();
        loginButton.click();
    }
});

if (new URLSearchParams(location.search).has("expired")) {
    document.querySelector("#box1 p").textContent = "Your session expired. Log in again.";
}
