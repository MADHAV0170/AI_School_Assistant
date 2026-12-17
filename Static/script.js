
document.addEventListener("DOMContentLoaded", () => {
    const sidebar = document.getElementById("sidebar");
    const main = document.getElementById("mainContent");

    const homeScreen = document.getElementById("homeScreen");
    const chatScreen = document.getElementById("chatScreen");
    const homeForm = document.getElementById("homeForm");
    const chatForm = document.getElementById("chatForm");

    const homeInput = document.getElementById("homeInput");
    const chatInput = document.getElementById("chatInput");
    const messages = document.getElementById("chatMessages");

    const openBtn = document.getElementById("openSidebarBtn");
    const closeBtn = document.getElementById("closeSidebarBtn");
    const newChatBtn = document.getElementById("newChatBtn");
    const dpsBtn = document.getElementById("dpsBtn");
    const surpriseBtn = document.getElementById("surpriseBtn");

    // Sidebar
    function closeSidebar() {
        sidebar.classList.add("closed");
        main.classList.add("expanded");
    }

    function openSidebar() {
        sidebar.classList.remove("closed");
        main.classList.remove("expanded");
    }

    openBtn.addEventListener("click", openSidebar);
    closeBtn.addEventListener("click", closeSidebar);

    if (window.innerWidth <= 760) {
        closeSidebar();
    }

    // Screens
    function showChat() {
        homeScreen.hidden = true;
        chatScreen.hidden = false;
        chatInput.focus();
    }

    function showHome() {
        chatScreen.hidden = true;
        homeScreen.hidden = false;

        messages.innerHTML = `
            <div class="message bot">
                Welcome to the DPS Hapur School Help Desk.
                What would you like to know?
            </div>
        `;

        homeInput.focus();

        document.querySelectorAll(".category-btn").forEach(button => {
            button.classList.remove("active");
        });
    }

    // Add a message safely
    function addMessage(text, type) {
        const element = document.createElement("div");
        element.className = "message " + type;
        element.textContent = text;
        messages.appendChild(element);
        messages.scrollTop = messages.scrollHeight;
        return element;
    }

    // Ask the school help desk
    async function askSchoolDesk(question) {
        const cleanQuestion = question.trim();
        if (!cleanQuestion) return;

        showChat();
        addMessage(cleanQuestion, "user");

        const typing = addMessage("Checking school information...", "bot");

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: cleanQuestion })
            });

            if (!response.ok) {
                throw new Error("Server returned " + response.status);
            }

            const data = await response.json();
            typing.textContent = data.answer ||
                "I couldn't find that information. Please contact the school office.";

        } catch (error) {
            console.error(error);
            typing.textContent =
                "I couldn't connect to the school help desk. Please check that web_app.py is running.";
        }

        messages.scrollTop = messages.scrollHeight;
    }

    // Homepage search
    homeForm.addEventListener("submit", event => {
        event.preventDefault();
        const question = homeInput.value;
        homeInput.value = "";
        askSchoolDesk(question);
    });

    // Chat search
    chatForm.addEventListener("submit", event => {
        event.preventDefault();
        const question = chatInput.value;
        chatInput.value = "";
        askSchoolDesk(question);
    });

    // DPS Hapur quick button
    dpsBtn.addEventListener("click", () => {
        askSchoolDesk("Tell me about DPS Hapur");
    });

    // Surprise Me
    surpriseBtn.addEventListener("click", async () => {
        surpriseBtn.disabled = true;

        try {
            const response = await fetch("/api/surprise");

            if (!response.ok) {
                throw new Error("Could not load a question");
            }

            const data = await response.json();
            await askSchoolDesk(data.question);

        } catch (error) {
            console.error(error);
            showChat();
            addMessage(
                "I couldn't load a question. Please try again.",
                "bot"
            );
        } finally {
            surpriseBtn.disabled = false;
        }
    });

    // School-information shortcuts
    document.querySelectorAll(".category-btn").forEach(button => {
        button.addEventListener("click", () => {
            document.querySelectorAll(".category-btn").forEach(item => {
                item.classList.remove("active");
            });

            button.classList.add("active");

            if (window.innerWidth <= 760) {
                closeSidebar();
            }

            askSchoolDesk(button.dataset.query);
        });
    });

    // New conversation
    newChatBtn.addEventListener("click", () => {
        showHome();

        if (window.innerWidth <= 760) {
            closeSidebar();
        }
    });

    // Particle animation
    const canvas = document.getElementById("particleCanvas");
    const ctx = canvas.getContext("2d");

    let particles = [];
    let width = 0;
    let height = 0;
    let mouse = { x: -1000, y: -1000 };
    let bursts = [];

    const particleCount = 75;
    const connectionDistance = 125;

    function resizeCanvas() {
        const ratio = Math.min(window.devicePixelRatio || 1, 2);

        width = window.innerWidth;
        height = window.innerHeight;

        canvas.width = width * ratio;
        canvas.height = height * ratio;
        canvas.style.width = width + "px";
        canvas.style.height = height + "px";

        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

        particles = [];

        for (let i = 0; i < particleCount; i++) {
            particles.push({
                x: Math.random() * width,
                y: Math.random() * height,
                vx: (Math.random() - 0.5) * 0.45,
                vy: (Math.random() - 0.5) * 0.45,
                size: Math.random() * 2 + 1
            });
        }
    }

    window.addEventListener("resize", resizeCanvas);

    window.addEventListener("pointermove", event => {
        mouse.x = event.clientX;
        mouse.y = event.clientY;
    });

    window.addEventListener("pointerleave", () => {
        mouse.x = -1000;
        mouse.y = -1000;
    });

    // Small ripple when a user clicks
    document.addEventListener("click", event => {
        bursts.push({
            x: event.clientX,
            y: event.clientY,
            radius: 4,
            alpha: 0.65
        });
    });

    function animateParticles() {
        ctx.clearRect(0, 0, width, height);

        particles.forEach((p, i) => {
            const dx = mouse.x - p.x;
            const dy = mouse.y - p.y;
            const distance = Math.sqrt(dx * dx + dy * dy);

            if (distance < 115 && distance > 0) {
                const force = (115 - distance) / 115;
                p.vx -= (dx / distance) * force * 0.025;
                p.vy -= (dy / distance) * force * 0.025;
            }

            p.x += p.vx;
            p.y += p.vy;

            p.vx *= 0.995;
            p.vy *= 0.995;

            if (p.x < 0 || p.x > width) p.vx *= -1;
            if (p.y < 0 || p.y > height) p.vy *= -1;

            ctx.beginPath();
            ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
            ctx.fillStyle = "rgba(45,125,255,.55)";
            ctx.fill();

            for (let j = i + 1; j < particles.length; j++) {
                const other = particles[j];
                const lx = p.x - other.x;
                const ly = p.y - other.y;
                const lineDistance = Math.sqrt(lx * lx + ly * ly);

                if (lineDistance < connectionDistance) {
                    const opacity =
                        (1 - lineDistance / connectionDistance) * 0.19;

                    ctx.beginPath();
                    ctx.moveTo(p.x, p.y);
                    ctx.lineTo(other.x, other.y);
                    ctx.strokeStyle = `rgba(45,125,255,${opacity})`;
                    ctx.lineWidth = 1;
                    ctx.stroke();
                }
            }
        });

        bursts = bursts.filter(burst => burst.alpha > 0.02);

        bursts.forEach(burst => {
            ctx.beginPath();
            ctx.arc(burst.x, burst.y, burst.radius, 0, Math.PI * 2);
            ctx.strokeStyle = `rgba(40,120,255,${burst.alpha})`;
            ctx.lineWidth = 1.5;
            ctx.stroke();

            burst.radius += 2.2;
            burst.alpha *= 0.94;
        });

        requestAnimationFrame(animateParticles);
    }

    resizeCanvas();
    animateParticles();
});
