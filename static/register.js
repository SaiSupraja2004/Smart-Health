document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("registerForm");
    const errorBox = document.getElementById("errorMessage");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value.trim();

        try {
            const res = await axios.post("/register", { email, password });

            if (res.data.success) {
                window.location.href = "/login";
            }
        } catch (err) {
            errorBox.textContent = err.response?.data?.message || "Registration failed";
            errorBox.classList.remove("hidden");
        }
    });
});
