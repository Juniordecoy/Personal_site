const twist = document.querySelector('#twist');
if (twist) {
  const floors = document.querySelectorAll('[data-floor]');
  const draw = () => {
    floors.forEach((floor, index) => {
      const angle = 45 + index * twist.valueAsNumber / (floors.length - 1);
      floor.setAttribute('transform', 'rotate(' + angle + ')');
      floor.querySelectorAll('use[transform]').forEach((edge, i) => {
        edge.setAttribute('transform', 'rotate(' + -angle + ') translate(0 ' + (12 - i * 4) + ') rotate(' + angle + ')');
      });
    });
    document.querySelector('output').value = twist.value + '°';
  };
  twist.parentElement.hidden = false;
  twist.addEventListener('input', draw);
  draw();
}

const viewer = document.querySelector('dialog');
if (viewer?.showModal) {
  const links = [...document.querySelectorAll('.gallery a')];
  const [close, prev, next] = viewer.querySelectorAll('button');
  let current = 0;
  function show(index) {
    current = (index + links.length) % links.length;
    const image = links[current].querySelector('img');
    viewer.querySelector('img').src = image.src;
    viewer.querySelector('img').alt = image.alt;
    viewer.querySelector('span').textContent = image.alt;
  }
  links.forEach((link, i) => link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    show(i);
    viewer.showModal();
  }));
  close.onclick = () => viewer.close();
  prev.onclick = () => show(current - 1);
  next.onclick = () => show(current + 1);
  viewer.onkeydown = event => {
    if (event.key === 'ArrowLeft') prev.click();
    if (event.key === 'ArrowRight') next.click();
  };
}
