(() => {
  const study = document.querySelector('#pergola');
  const canvas = document.querySelector('#pergola canvas, #pergola-preview');
  const ctx = canvas?.getContext('2d');
  if (!ctx) return;
  const timber = ['#d9ded3', '#939f99', '#65726f'];
  const copper = ['#ffae74', '#ff8347', '#b84e26'];

  // Draw in a 600 by 420 viewport, with twice the resolution for fine edges.
  ctx.scale(2, 2);
  function path(points) {
    ctx.beginPath();
    for (const [x, y, z = 0] of points) {
      ctx.lineTo(300 + 21 * (x - y), 264 + 10 * (x + y) - 24 * z);
    }
    ctx.closePath();
  }

  function face(points, fill) {
    path(points);
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.strokeStyle = '#202625';
    ctx.lineWidth = 0.7;
    ctx.stroke();
  }

  function box([x, y, z, width, depth, height, colors]) {
    const a = x + width, b = y + depth, c = z + height;
    face([[x,b,z],[a,b,z],[a,b,c],[x,b,c]], colors[1]);
    face([[a,y,z],[a,b,z],[a,b,c],[a,y,c]], colors[2]);
    face([[x,y,c],[a,y,c],[a,b,c],[x,b,c]], colors[0]);
  }

  function draw(n, elevation) {
    const parts = [];
    for (const x of [-4.8, 4.4]) {
      for (const y of [-3.8, 3.4]) {
        parts.push([x, y, 0, .4, .4, 5.9, timber]);
      }
    }
    for (const y of [-3.8, 3.4]) parts.push([-5.4,y,5.9,10.8,.4,.48,timber]);
    for (let i = 0; i < n; i++) {
      parts.push([-5.15 + i * 10 / (n - 1), -4.4, 6.38, .3, 8.8, .32, copper]);
    }

    ctx.clearRect(0, 0, 600, 420);
    ctx.strokeStyle = '#3d4543';
    ctx.lineWidth = .7;
    for (let i = -24; i <= 24; i += 2) {
      path([[i,-30],[i,30]]);
      ctx.stroke();
      path([[-30,i],[30,i]]);
      ctx.stroke();
    }
    box([-7,-6,-.42,14,12,.42,['#c3c7ba','#85908b','#5b6664']]);
    for (let x = -7; x < 7; x += 2) {
      for (let y = -6; y < 6; y += 2) {
        face([[x,y],[x+2,y],[x+2,y+2],[x,y+2]], '#c3c7ba');
      }
    }

    // Project the box silhouettes onto the patio at a fixed sun azimuth.
    const reach = 1 / Math.tan(elevation * Math.PI / 180);
    const dx = .8 * reach, dy = .6 * reach;
    ctx.save();
    path([[-7,-6],[7,-6],[7,6],[-7,6]]);
    ctx.clip();
    ctx.fillStyle = '#687571';
    for (const [x,y,z,w,d,h] of parts) {
      const a = x + dx*z, b = y + dy*z;
      const u = a + dx*h, v = b + dy*h;
      path([[a,b],[a+w,b],[u+w,v],[u+w,v+d],[u,v+d],[a,b+d]]);
      ctx.fill();
    }
    ctx.restore();
    parts.forEach(box);
  }

  if (!study) {
    draw(12, 58);
    return;
  }
  const sun = study.querySelector('#sun');
  const slats = study.querySelector('#slats');
  function update() {
    study.querySelector('#angle').value = sun.value + '°';
    study.querySelector('#count').value = slats.value;
    draw(slats.valueAsNumber, sun.valueAsNumber);
  }
  study.querySelector('.shade-controls').hidden = false;
  sun.addEventListener('input', update);
  slats.addEventListener('input', update);
  update();
})();
