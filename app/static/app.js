
let token = localStorage.getItem("token") || "";


async function api(path, options = {}) {

    const headers = options.headers || {};

    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    if (options.body &&
        !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(path, {
        ...options,
        headers
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Request failed");
    }

    return data;
}


function toggleRegister() {

    document.getElementById("loginForm")
        .classList.toggle("hidden");

    document.getElementById("registerForm")
        .classList.toggle("hidden");
}


async function register() {

    try {

        const result = await api("/auth/register", {
            method: "POST",

            body: JSON.stringify({
                name: regName.value,
                email: regEmail.value,
                password: regPassword.value,
                organization_name: regOrg.value
            })
        });

        document.getElementById("authMessage").textContent =
            result.message + ". Invite code: " + result.invite_code;

        toggleRegister();

    } catch (error) {
        document.getElementById("authMessage").textContent =
            error.message;
    }
}


async function login() {

    try {

        const result = await api("/auth/login", {
            method: "POST",

            body: JSON.stringify({
                email: loginEmail.value,
                password: loginPassword.value
            })
        });

        token = result.access_token;

        localStorage.setItem("token", token);

        openWorkspace(result.name);

    } catch (error) {
        document.getElementById("authMessage").textContent =
            error.message;
    }
}


function openWorkspace(name) {

    document.getElementById("authPanel")
        .classList.add("hidden");

    document.getElementById("workspace")
        .classList.remove("hidden");

    document.getElementById("who").textContent =
        "Welcome, " + name;

    loadDocuments();
}


function logout() {

    token = "";

    localStorage.removeItem("token");

    location.reload();
}


async function uploadFile() {

    const file = document.getElementById("fileInput").files[0];

    if (!file) {
        alert("Please select a document");
        return;
    }

    const form = new FormData();

    form.append("file", file);

    try {

        const result = await api("/documents/upload", {
            method: "POST",
            body: form
        });

        document.getElementById("uploadMessage").textContent =
            result.message;

        loadDocuments();

    } catch (error) {
        alert(error.message);
    }
}


async function loadDocuments() {

    try {

        const docs = await api("/documents/");

        const list = document.getElementById("documentList");

        list.innerHTML = "";

        docs.forEach(doc => {

            const item = document.createElement("div");

            item.className = "doc";

            item.textContent =
                doc.file_name + " - " + doc.status;

            list.appendChild(item);
        });

    } catch (error) {
        console.error(error);
    }
}


async function askQuestion() {

    const question = document.getElementById("question").value;

    const resultBox = document.getElementById("chatResult");

    if (!question.trim()) return;

    resultBox.textContent = "Searching documents...";

    try {

        const result = await api("/chat", {
            method: "POST",

            body: JSON.stringify({
                question: question
            })
        });

        resultBox.textContent = result.answer;

        if (result.sources.length) {

            const sourceText = document.createElement("p");

            sourceText.textContent =
                "Sources: " +
                result.sources.map(s => s.file_name).join(", ");

            resultBox.appendChild(sourceText);
        }

    } catch (error) {
        resultBox.textContent = error.message;
    }
}


// Restore login after refreshing the page
if (token) {

    api("/documents/")
        .then(() => openWorkspace("Team member"))
        .catch(() => logout());
}
