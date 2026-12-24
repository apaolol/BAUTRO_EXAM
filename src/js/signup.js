const signupForm = document.getElementById("box1");

signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = event.submitter || signupForm.querySelector("button");
    const data = {
        full_name: document.getElementById("fullname").value,
        username: document.getElementById("username").value,
        email: document.getElementById("email").value,
        password: document.getElementById("password").value,
    };
    if (button.disabled) return;
    button.disabled = true;
    try {
        await api("/users", { method: "POST", data, publicRequest: true });
        try {
            await signIn(data.username, data.password);
            location.replace("feed.html");
        } catch (error) {
            alert("Account created. Log in to continue. " + error.message);
            location.replace("login.html");
        }
    } catch (error) {
        reportError(error);
    } finally {
        button.disabled = false;
    }
});
