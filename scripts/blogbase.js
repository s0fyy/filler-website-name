document.querySelectorAll("evideo").forEach(header => {
    if (!header.id) return;

    header.outerHTML = `
    <video type="video/mp4" controls>
    <source src="${header.id}" type="video/mp4">
    Your browser doesn't support the video tag.
    </video>
    `;
});

/* document.querySelectorAll("h1, h2, h3").forEach(header => {
    if (!header.id) return;

    let id = header.id;

    let btn = document.createElement("img");
    btn.src = "https://www.svgrepo.com/show/532867/link.svg";
    btn.alt = "Copy link";
    btn.title = "Copy link";

    btn.style.cursor = "pointer";
    btn.style.boxShadow = "0px 0px 0px white";
    btn.className = "hover";
    btn.style.marginLeft = "0.4em";
    btn.style.marginTop = "0.8em";
    btn.style.visibility = "hidden";
    btn.style.filter = "invert(100%)";
    btn.style.height = "1em";
    btn.style.width = "auto";
    btn.style.verticalAlign = "middle";

    btn.onclick = () => {
        let baseUrl = window.location.href.split('#')[0];
        let url = `${baseUrl}#${encodeURIComponent(id)}`;
        navigator.clipboard.writeText(url).then(() => {
            btn.style.filter = "invert(55%) sepia(84%) saturate(457%) hue-rotate(184deg) brightness(32%) contrast(92%)";
            setTimeout(() => {
                btn.style.filter = "invert(100%)";
            }, 1000);
        });
    };

    header.addEventListener("mouseenter", () => btn.style.visibility = "visible");
    header.addEventListener("mouseleave", () => btn.style.visibility = "hidden");

    header.appendChild(btn);
}); */