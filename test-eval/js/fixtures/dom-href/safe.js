module.exports.setLink = function (q) {
  let href = "#";
  try {
    const u = new URL(q, "https://example.com");
    if (["http:", "https:"].includes(u.protocol)) href = u.toString();
  } catch (e) {}
  document.querySelector("#link").setAttribute("href", href);
};
