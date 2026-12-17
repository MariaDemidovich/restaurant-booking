const dateInput = document.getElementById("booking-date");
const timeInput = document.getElementById("start-time");
const durationSelect = document.getElementById("duration");
const guestsSelect = document.getElementById("guests-count");
const checkBtn = document.getElementById("check-btn");
const tablesLayer = document.getElementById("tables-layer");

const modal = document.getElementById("booking-modal");
const closeModalBtn = document.getElementById("close-modal");
const bookingForm = document.getElementById("booking-form");
const formError = document.getElementById("form-error");
const toast = document.getElementById("toast");

// Встановлюємо сьогоднішню дату за замовчуванням
const today = new Date().toISOString().split("T")[0];
dateInput.value = today;
dateInput.min = today;

function calculateEndTime(startTimeStr, durationHours) {
    const [hours, minutes] = startTimeStr.split(":").map(Number);
    const totalMinutes = hours * 60 + minutes + durationHours * 60;
    const endH = Math.floor(totalMinutes / 60) % 24;
    const endM = totalMinutes % 60;
    return `${String(endH).padStart(2, "0")}:${String(endM).padStart(2, "0")}`;
}

function showToast(message) {
    toast.textContent = message;
    toast.classList.remove("hidden");
    setTimeout(() => toast.classList.add("hidden"), 4000);
}

async function loadTables() {
    const dateVal = dateInput.value;
    const startVal = timeInput.value;
    const durationVal = Number(durationSelect.value);
    const guestsVal = Number(guestsSelect.value);

    if (!dateVal || !startVal) return;

    const endVal = calculateEndTime(startVal, durationVal);

    try {
        const response = await fetch(
            `/api/tables?booking_date=${dateVal}&start_time=${startVal}&end_time=${endVal}`
        );
        const tables = await response.json();
        renderSVGMap(tables, guestsVal, dateVal, startVal, endVal);
    } catch (err) {
        console.error("Помилка завантаження столиків:", err);
    }
}

function createSvgEl(tag, attrs = {}) {
    const svgNS = "http://www.w3.org/2000/svg";
    const el = document.createElementNS(svgNS, tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
    return el;
}

function addChair(group, x, y, w = 22, h = 14) {
    group.appendChild(createSvgEl("rect", {
        x: x - w / 2,
        y: y - h / 2,
        width: w,
        height: h,
        rx: 4,
        class: "furniture"
    }));
}

function renderSVGMap(tables, guestsCount, dateVal, startVal, endVal) {
    tablesLayer.innerHTML = "";

    tables.forEach((table) => {
        const isTooSmall = table.seats < guestsCount;
        let cssState = table.status;
        if (table.status === "free" && isTooSmall) {
            cssState = "too-small";
        }

        const group = createSvgEl("g", {
            class: `table-group ${cssState}`,
            transform: `translate(${table.svg_x}, ${table.svg_y})`,
        });

        const n = table.table_number;

        if ([1, 2, 3, 9, 12].includes(n)) {
            // Круглий столик на 2 місця (стільці по боках)
            addChair(group, -42, 0, 14, 24);
            addChair(group, 42, 0, 14, 24);
            group.appendChild(createSvgEl("circle", { cx: 0, cy: 0, r: 29, class: "table-shape" }));

        } else if (n === 4) {
            // Прямокутний стіл біля кутового вікна (4 місця: 2 зверху, 2 знизу)
            [-24, 24].forEach((cx) => {
                addChair(group, cx, -36, 24, 14);
                addChair(group, cx, 36, 24, 14);
            });
            group.appendChild(createSvgEl("rect", { x: -48, y: -24, width: 96, height: 48, rx: 10, class: "table-shape" }));

        } else if (n === 5) {
            // Диванна зона зліва (6 місць: довгий диван зліва + 3 стільці справа)
            group.appendChild(createSvgEl("rect", { x: -72, y: -58, width: 28, height: 116, rx: 10, class: "furniture" }));
            group.appendChild(createSvgEl("rect", { x: -72, y: -58, width: 9, height: 116, rx: 4, class: "furniture" }));
            [-36, 0, 36].forEach((cy) => addChair(group, 48, cy, 15, 24));
            group.appendChild(createSvgEl("rect", { x: -34, y: -58, width: 68, height: 116, rx: 12, class: "table-shape" }));

        } else if (n === 6) {
            // Диванна зона зліва (4 місця: диван зліва + 2 стільці справа)
            group.appendChild(createSvgEl("rect", { x: -72, y: -42, width: 28, height: 84, rx: 10, class: "furniture" }));
            group.appendChild(createSvgEl("rect", { x: -72, y: -42, width: 9, height: 84, rx: 4, class: "furniture" }));
            [-20, 20].forEach((cy) => addChair(group, 48, cy, 15, 24));
            group.appendChild(createSvgEl("rect", { x: -34, y: -42, width: 68, height: 84, rx: 12, class: "table-shape" }));

        } else if (n === 7) {
            // Круглий стіл по центру залу (4 місця по периметру)
            addChair(group, 0, -44, 24, 14);
            addChair(group, 0, 44, 24, 14);
            addChair(group, -44, 0, 14, 24);
            addChair(group, 44, 0, 14, 24);
            group.appendChild(createSvgEl("circle", { cx: 0, cy: 0, r: 32, class: "table-shape" }));

        } else if (n === 8) {
            // Великий прямокутний стіл для компанії (6 місць: 3 зверху, 3 знизу)
            [-38, 0, 38].forEach((cx) => {
                addChair(group, cx, -40, 24, 14);
                addChair(group, cx, 40, 24, 14);
            });
            group.appendChild(createSvgEl("rect", { x: -64, y: -28, width: 128, height: 56, rx: 12, class: "table-shape" }));

        } else {
            // Тераса №10, №11 (прямокутні по 4 місця)
            [-24, 24].forEach((cx) => {
                addChair(group, cx, -36, 24, 14);
                addChair(group, cx, 36, 24, 14);
            });
            group.appendChild(createSvgEl("rect", { x: -48, y: -24, width: 96, height: 48, rx: 10, class: "table-shape" }));
        }

        // Номер столика
        const title = createSvgEl("text", { x: 0, y: -2, class: "table-title" });
        title.textContent = `№${table.table_number}`;
        group.appendChild(title);

        // Підпис кількості місць або статусу
        const subtitle = createSvgEl("text", { x: 0, y: 13, class: "table-seats" });
        subtitle.textContent = table.status === "booked" ? "Зайнято" : `${table.seats} місць`;
        group.appendChild(subtitle);

        if (cssState === "free") {
            group.addEventListener("click", () =>
                openBookingModal(table, dateVal, startVal, endVal, guestsCount)
            );
        }

        tablesLayer.appendChild(group);
    });
}

function openBookingModal(table, dateVal, startVal, endVal, guestsCount) {
    document.getElementById("selected-table-id").value = table.id;
    document.getElementById("modal-title").textContent = `Бронювання столика №${table.table_number}`;
    document.getElementById("modal-subtitle").textContent =
        `${table.zone} • ${dateVal} з ${startVal} до ${endVal} • Гостей: ${guestsCount}`;
    formError.classList.add("hidden");
    modal.classList.remove("hidden");
}

closeModalBtn.addEventListener("click", () => modal.classList.add("hidden"));
modal.addEventListener("click", (e) => {
    if (e.target === modal) modal.classList.add("hidden");
});

bookingForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    formError.classList.add("hidden");

    const startVal = timeInput.value;
    const durationVal = Number(durationSelect.value);

    const payload = {
        table_id: Number(document.getElementById("selected-table-id").value),
        guest_name: document.getElementById("guest-name").value.trim(),
        guest_phone: document.getElementById("guest-phone").value.trim(),
        guests_count: Number(guestsSelect.value),
        booking_date: dateInput.value,
        start_time: startVal,
        end_time: calculateEndTime(startVal, durationVal),
        preorder_items: document.getElementById("preorder-items").value.trim() || null,
        comment: document.getElementById("booking-comment").value.trim() || null,
    };

    try {
        const res = await fetch("/api/bookings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const data = await res.json();

        if (!res.ok) {
            formError.textContent = data.detail || "Помилка при бронюванні";
            formError.classList.remove("hidden");
            return;
        }

        modal.classList.add("hidden");
        bookingForm.reset();
        showToast(`✅ ${data.message} (Столик №${data.table_number})`);
        loadTables(); // Оновлюємо карту — столик одразу стане червоним
    } catch (err) {
        formError.textContent = "Помилка з'єднання із сервером";
        formError.classList.remove("hidden");
    }
});

// Автооновлення схеми при зміні будь-якого фільтра
[dateInput, timeInput, durationSelect, guestsSelect, checkBtn].forEach((el) => {
    el.addEventListener("change", loadTables);
});
checkBtn.addEventListener("click", loadTables);

// Перше завантаження при відкритті сторінки
loadTables();
