const CENTRES = [
{
    id:1,
    name:"Airtel Remera Service Centre",
    area:"Remera, Kigali",
    waitingTime:25,
    peopleWaiting:6,
    status:"available"
}
,
{
    id:2,
    name:"Airtel Kacyiru Service Centre",
    area:"Kacyiru, Kigali",
    waitingTime:15,
    peopleWaiting:3,
    status:"available"
}
,
{
    id:3,
    name:"Airtel City Centre",
    area:"City Centre, Kigali",
    waitingTime:40,
    peopleWaiting:10,
    status:"busy"
}
];
const SERVICES=["SIM Registration",
"SIM Replacement",
"Mobile Money",
"Customer Support",
"Account Services",
"Other Services"];
const read=(key,fallback)=> {
    try {
        return JSON.parse(localStorage.getItem(key)) ?? fallback
    }
    catch {
        return fallback
    }
}
;
const save=(key,value)=>localStorage.setItem(key,JSON.stringify(value));
const currentTicket=()=>read("myTurnTicket",null);
const addNotification=(title,message)=> {
    const items=read("myTurnNotifications",[]);
    items.unshift( {
        id:Date.now(),title,message,date:new Date().toLocaleString(),read:false
    }
    );
    save("myTurnNotifications",items)
}
;
function navToggle() {
    const b=document.getElementById("menuButton"),
    s=document.getElementById("sidebar");
    if(b&&s)b.addEventListener("click",()=>s.classList.toggle("open"))
}
function logout() {
    localStorage.removeItem("myTurnUser");
    location.href="login.html"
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
