
document.addEventListener("DOMContentLoaded", function () {
    const textarea = document.querySelector(
        'textarea[name="sentence"]'
    );

    const counter = document.getElementById("charCount");

    if (textarea && counter) {
        function updateCount() {
            counter.textContent = textarea.value.length + " / 2000";
        }

        textarea.addEventListener("input", updateCount);
        updateCount();
    }

    // Smooth appearance for cards
    const cards = document.querySelectorAll(
        ".feature-card, .project-card, .stat-card"
    );

    cards.forEach(function (card, index) {
        card.style.animation = "fadeUp 0.5s ease both";
        card.style.animationDelay = (index * 0.07) + "s";
    });
});
