document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("loginForm");
    const errorBox = document.getElementById("errorMessage");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value.trim();

        try {
            const res = await axios.post("/login", { email, password });

            if (res.data.success) {
                localStorage.setItem("userToken", res.data.token);
                window.location.href = "/";
            }
        } catch (err) {
            errorBox.textContent = err.response?.data?.message || "Login failed";
            errorBox.classList.remove("hidden");
        }
    });
});
