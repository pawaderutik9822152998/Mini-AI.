document.addEventListener("DOMContentLoaded", () => {
    const passwordInputs = document.querySelectorAll('input[type="password"]');

    passwordInputs.forEach(input => {
        input.addEventListener("input", () => {
            input.setCustomValidity("");

            if (input.value.length > 0 && input.value.length < 6) {
                input.setCustomValidity("Password must contain at least 6 characters.");
            }
        });
    });
});