/* ==========================================================
   OneSphere - Global Client-Side JavaScript
   ========================================================== */

document.addEventListener("DOMContentLoaded", () => {

    // ========================================================
    // 1. Form Submit Handling
    // ========================================================

    const forms = document.querySelectorAll("form");

    forms.forEach((form) => {

        form.addEventListener("submit", () => {

            const submitButton = form.querySelector(
                "button[type='submit']"
            );

            if (submitButton) {
                submitButton.disabled = true;

                submitButton.innerHTML =
                    "<i class='fa-solid fa-spinner fa-spin'></i> Processing...";
            }
        });
    });


    // ========================================================
    // 2. Mobile Number Validation
    // ========================================================

    const phoneInputs = document.querySelectorAll(
        "input[type='tel']"
    );

    phoneInputs.forEach((input) => {

        input.addEventListener("input", () => {

            input.value = input.value
                .replace(/\D/g, "")
                .slice(0, 10);
        });
    });


    // ========================================================
    // 3. PIN Validation
    // ========================================================

    const pinInputs = document.querySelectorAll(
        ".pin-input"
    );

    pinInputs.forEach((input) => {

        input.addEventListener("input", () => {

            input.value = input.value
                .replace(/\D/g, "")
                .slice(0, 4);
        });
    });


    // ========================================================
    // JavaScript Loaded Message
    // ========================================================

    console.log(
        "OneSphere JavaScript Loaded Successfully!"
    );

});