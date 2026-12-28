function randomAngle() {
    return Math.floor(Math.random() * 360);
}

function randomizeColor(e) {
    e.target.style.color = `hsl(${randomAngle()} 50% 50%)`;
}

const heading = document.querySelector("h1 span");

heading.addEventListener("click", randomizeColor);