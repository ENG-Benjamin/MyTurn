const CENTRES = window.MYTURN_CENTRES || [];
const read=(key,fallback)=> {
    const serverData = {
        myTurnTicket: window.MYTURN_TICKET,
        myTurnTicketHistory: window.MYTURN_HISTORY,
        myTurnNotifications: window.MYTURN_NOTIFICATIONS
    };
    if (Object.prototype.hasOwnProperty.call(serverData, key)) {
        return serverData[key] ?? fallback;
    }
}
;
const currentTicket=()=>read("myTurnTicket",null);
const escapeHTML=value=>String(value??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#039;"}[ch]));
function navToggle() {
    const b=document.getElementById("menuButton"),
    s=document.getElementById("sidebar");
    if(b&&s)b.addEventListener("click",()=>s.classList.toggle("open"))
}
function logout(event) {
    event.preventDefault();
    document.getElementById("logoutForm")?.requestSubmit()
}
function renderSidebarActive() {
    const page=location.pathname.split("/").pop();
    document.querySelectorAll(".side-nav a").forEach(a=> {
        if(a.getAttribute("href")===page)a.classList.add("active")
    }
    )
}
function initApp() {
    navToggle();
    renderSidebarActive();
    document.querySelectorAll("[data-logout]").forEach(b=>b.addEventListener("click",logout))
}
document.addEventListener("DOMContentLoaded",initApp);
