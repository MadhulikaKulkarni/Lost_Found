const API = "http://127.0.0.1:5000";

let currentUser = {}; // will store {name, year, branch}

// ===== REGISTER =====
document.getElementById("register-btn").addEventListener("click", () => {
    const name = document.getElementById("reg-name").value;
    const year = document.getElementById("reg-year").value;
    const branch = document.getElementById("reg-branch").value;

    if (!name || !year || !branch) {
        document.getElementById("reg-msg").innerText = "Please fill all fields!";
        return;
    }

    // Save user info in current session
    currentUser = { name, year, branch };

    // Hide registration, show lost & found section
    document.getElementById("register-section").style.display = "none";
    document.getElementById("lostfound-section").style.display = "block";

    // Display welcome message
    document.getElementById("welcome-msg").innerText = `Hi ${name}, welcome to Lost & Found!`;

    // Initial load of items
    loadItems();
});

// ===== REPORT ITEM =====
document.getElementById("report-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.target;
    const formData = new FormData(form);

    // Attach reporter info
    formData.append("reporter_id", currentUser.name); 

    const res = await fetch(API + "/items/add", {
        method: "POST",
        body: formData
    });
    const data = await res.json();
    document.getElementById("report-msg").innerText = data.message || data.error;
    if (res.ok) {
        form.reset();
        loadItems();
    }
});

// ===== LOAD ITEMS =====
async function loadItems() {
    const container = document.getElementById("itemsContainer");
    container.innerHTML = "";
    try {
        const res = await fetch(API + "/items/all");
        const items = await res.json();

        items.forEach(item => {
            const div = document.createElement("div");
            div.classList.add("item");
            div.classList.add(item.type === "lost" ? "lost" : "found");

            div.innerHTML = `
                <img src="${item.image_url}" alt="${item.item_name}">
                <h3>${item.item_name}</h3>
                <p><b>Type:</b> ${item.type}</p>
                <p><b>Reported by:</b> ${item.reporter_id || "Unknown"}</p>
                <p><b>Found by:</b> ${item.finder_name || "-"}</p>
                <p><b>Location:</b> ${item.location}</p>
                <p><b>Meet Time:</b> ${item.meet_time || "-"}</p>
                <p><b>Meet Location:</b> ${item.meet_location || "-"}</p>
                <div>
                    <input type="text" placeholder="Finder Name" id="finder-${item.id}">
                    <input type="text" placeholder="Meet Time" id="time-${item.id}">
                    <input type="text" placeholder="Meet Location" id="place-${item.id}">
                    <button onclick="updateItem(${item.id})">Update as Finder</button>
                    <button onclick="markReceived(${item.id})">Mark as Received / Delete</button>
                </div>
            `;
            container.appendChild(div);
        });
    } catch (err) {
        console.error(err);
    }
}

// ===== UPDATE ITEM =====
async function updateItem(id) {
    const finder_name = document.getElementById(`finder-${id}`).value;
    const meet_time = document.getElementById(`time-${id}`).value;
    const meet_location = document.getElementById(`place-${id}`).value;

    if (!finder_name || !meet_time || !meet_location) {
        alert("Please fill all finder details!");
        return;
    }

    const res = await fetch(`${API}/items/update/${id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ finder_name, meet_time, meet_location })
    });
    const data = await res.json();
    alert(data.message);
    loadItems();
}

// ===== MARK RECEIVED =====
async function markReceived(id) {
    const res = await fetch(`${API}/items/received/${id}`, { method: "POST" });
    const data = await res.json();
    alert(data.message);
    loadItems();
}

// ===== SEARCH =====
document.getElementById("search").addEventListener("keyup", function() {
    let filter = this.value.toLowerCase();
    let items = document.querySelectorAll(".item");
    items.forEach(item => {
        let text = item.textContent.toLowerCase();
        item.style.display = text.includes(filter) ? "block" : "none";
    });
});
