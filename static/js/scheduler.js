const initial = [
  {name:'Lighting', room:'Room A', start:9, hours:2},
  {name:'Portraits', room:'Room A', start:10, hours:2},
  {name:'Interiors', room:'Room B', start:12, hours:3},
  {name:'Editing', room:'Room A', start:14, hours:2}
];
const bookings = document.querySelector('#bookings');
const filter = document.querySelector('#filter');
const time = n => String(n).padStart(2, '0') + ':00';
let sessions;

function overlaps(a, b) {
  return a !== b && a.room === b.room &&
    a.start < b.start + b.hours && b.start < a.start + a.hours;
}

function options(values, current, format = String) {
  return values.map(value =>
    `<option value="${value}" ${value === current ? 'selected' : ''}>${format(value)}</option>`
  ).join('');
}

function render(focusId) {
  const conflicts = sessions.filter(a => sessions.some(b => overlaps(a, b)));
  const hours = sessions.reduce((sum, item) => sum + item.hours, 0);
  document.querySelector('#metrics').textContent =
    `${sessions.length} sessions · ${hours} booked hours · ` +
    (conflicts.length ? conflicts.length + ' sessions in conflict' : 'No conflicts');
  bookings.replaceChildren();
  sessions.forEach((item, id) => {
    const conflict = conflicts.includes(item);
    if (filter.value === 'Conflicts' ? !conflict :
        filter.value !== 'All rooms' && filter.value !== item.room) return;
    const starts = Array.from({length: 11 - item.hours}, (_, i) => i + 8);
    const row = document.createElement('div');
    row.className = 'booking';
    row.innerHTML = `
      <strong>${item.name}</strong>
      <label>Room<select id="room${id}" aria-label="${item.name} room">${options(['Room A','Room B'], item.room)}</select></label>
      <label>Start<select id="start${id}" aria-label="${item.name} start">${options(starts, item.start, time)}</select></label>
      <span>Ends ${time(item.start + item.hours)}</span>
      <strong class="${conflict ? 'conflict' : ''}">${conflict ? 'Overlap' : 'Clear'}</strong>`;
    const [room, start] = row.querySelectorAll('select');
    const track = document.createElement('div');
    track.className = 'track';
    track.setAttribute('aria-hidden', 'true');
    const block = document.createElement('div');
    block.style.marginLeft = (item.start - 8) * 10 + '%';
    block.style.width = item.hours * 10 + '%';
    if (conflict) block.className = 'overlap';
    track.append(block);
    row.append(track);
    room.onchange = () => { item.room = room.value; render(room.id); };
    start.onchange = () => { item.start = Number(start.value); render(start.id); };
    bookings.append(row);
  });
  if (!bookings.childElementCount) bookings.textContent = 'No matching sessions.';
  if (focusId) (document.getElementById(focusId) || filter).focus();
}

function reset() {
  sessions = initial.map(item => ({...item}));
  filter.selectedIndex = 0;
  render();
}
filter.onchange = () => render();
document.querySelector('#reset').onclick = reset;
document.querySelector('#export').onclick = () => {
  const rows = sessions.map(item =>
    [item.name, item.room, time(item.start), time(item.start + item.hours),
     sessions.some(other => overlaps(item, other)) ? 'Overlap' : 'Clear'].join(','));
  const csv = ['Session,Room,Start,End,Status', ...rows].join('\r\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([csv], {type:'text/csv'}));
  link.download = 'studio-schedule.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
reset();
document.querySelector('#scheduler').hidden = false;
