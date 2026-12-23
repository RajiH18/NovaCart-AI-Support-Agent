let tickets = [];
let busy = false;

const table = document.getElementById("ticketTable");
const searchInput = document.getElementById("searchInput");
const priorityFilter = document.getElementById("priorityFilter");
const statusFilter = document.getElementById("statusFilter");
const notification = document.getElementById("notification");
const refreshButton = document.getElementById("refreshButton");

function notify(message) {
    notification.textContent = message;
}

async function fetchJSON(url, options = {}) {

    const response = await fetch(url, options);

    if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
    }

    return response.json();
}

function updateStatistics(stats) {

    document.getElementById("totalTickets").textContent =
        stats.total;

    document.getElementById("openTickets").textContent =
        stats.open;

    document.getElementById("progressTickets").textContent =
        stats.in_progress;

    document.getElementById("highTickets").textContent =
        stats.high_priority;

    document.getElementById("resolvedTickets").textContent =
        stats.resolved;
}

function createCell(text, className = "") {

    const cell = document.createElement("td");

    cell.textContent = text;
    cell.className = className;

    return cell;
}

function renderTickets() {

    const search = searchInput.value.toLowerCase();
    const priority = priorityFilter.value;
    const status = statusFilter.value;

    const filtered = tickets.filter(ticket => {

        const searchable = [
            ticket.ticket_id,
            ticket.message,
            ticket.reason
        ].join(" ").toLowerCase();

        return (
            searchable.includes(search) &&
            (priority === "all" || ticket.priority === priority) &&
            (status === "all" || ticket.status === status)
        );
    });

    table.replaceChildren();

    if (!filtered.length) {

        const row = document.createElement("tr");
        const cell = createCell("No matching tickets found.");

        cell.colSpan = 6;

        row.appendChild(cell);
        table.appendChild(row);

        return;
    }

    filtered.forEach(ticket => {

        const row = document.createElement("tr");

        row.appendChild(
            createCell(ticket.ticket_id, "ticket-id")
        );

        row.appendChild(createCell(ticket.message));

        row.appendChild(createCell(ticket.reason));

        const priorityCell = document.createElement("td");
        const badge = document.createElement("span");

        const safePriority = ["high", "medium", "low"]
            .includes(ticket.priority)
            ? ticket.priority
            : "medium";

        badge.className = `priority ${safePriority}`;
        badge.textContent = ticket.priority;

        priorityCell.appendChild(badge);
        row.appendChild(priorityCell);

        const date = new Date(ticket.created_at);

        row.appendChild(
            createCell(date.toLocaleString())
        );

        const statusCell = document.createElement("td");
        const select = document.createElement("select");

        const statuses = {
            open: "Open",
            in_progress: "In Progress",
            resolved: "Resolved"
        };

        Object.entries(statuses).forEach(([value, label]) => {

            const option = document.createElement("option");

            option.value = value;
            option.textContent = label;

            select.appendChild(option);
        });

        select.value = ticket.status;
        select.disabled = busy;

        select.addEventListener("change", () => {
            changeStatus(ticket.id, select.value);
        });

        statusCell.appendChild(select);
        row.appendChild(statusCell);

        table.appendChild(row);
    });
}

async function refreshDashboard() {

    const [ticketData, stats] = await Promise.all([
        fetchJSON("/api/tickets"),
        fetchJSON("/api/tickets/stats")
    ]);

    tickets = ticketData;

    updateStatistics(stats);
    renderTickets();
}

async function loadDashboard() {

    if (busy) return;

    busy = true;
    refreshButton.disabled = true;

    notify("Loading support tickets...");

    try {

        await refreshDashboard();

        notify("");

    } catch (error) {

        notify("Unable to load support tickets. Please retry.");

        console.error(error);

    } finally {

        busy = false;
        refreshButton.disabled = false;
        renderTickets();
    }
}

async function changeStatus(ticketId, status) {

    if (busy) return;

    busy = true;
    refreshButton.disabled = true;

    renderTickets();

    try {

        await fetchJSON(`/api/tickets/${ticketId}`, {

            method: "PATCH",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({ status })
        });

        notify("Ticket status updated successfully.");

        try {
            await refreshDashboard();
        } catch (error) {
            notify("Status saved. Refresh to load updated data.");
        }

    } catch (error) {

        notify("Failed to update ticket status.");

        console.error(error);

    } finally {

        busy = false;
        refreshButton.disabled = false;
        renderTickets();
    }
}

searchInput.addEventListener("input", renderTickets);
priorityFilter.addEventListener("change", renderTickets);
statusFilter.addEventListener("change", renderTickets);
refreshButton.addEventListener("click", loadDashboard);

loadDashboard();