const messageButton = document.querySelector("#messageButton");
const message = document.querySelector("#message");

messageButton.addEventListener("click", () => {
  message.textContent = "Hello! Thanks for visiting my profile.";
});
