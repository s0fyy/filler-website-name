// Blogs page: writer tabs + search box.
const posts = [...document.querySelectorAll(".post-card")];
const tabs = [...document.querySelectorAll(".tab")];
const search = document.querySelector(".search");
const empty = document.querySelector(".empty");

function filterPosts() {
  const tab = tabs.find(t => t.classList.contains("on"));
  const writer = tab ? tab.dataset.writer : "all";
  const query = search ? search.value.trim().toLowerCase() : "";
  let shown = 0;
  posts.forEach(post => {
    const match = (writer === "all" || post.dataset.writer.split(",").includes(writer)) && post.dataset.search.includes(query);
    post.hidden = !match;
    if (match) shown++;
  });
  if (empty) empty.hidden = shown > 0;
}

tabs.forEach(tab => tab.addEventListener("click", () => {
  tabs.forEach(t => t.classList.toggle("on", t === tab));
  filterPosts();
}));
if (search) search.addEventListener("input", filterPosts);
