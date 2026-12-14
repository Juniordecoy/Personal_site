const filter = document.getElementById('filter');
const tools = [...document.querySelectorAll('#tools details')];
function filterTools() {
  for (const tool of tools) {
    tool.hidden = filter.value === 'requires-approval'
      ? tool.dataset.approval !== 'yes'
      : !!filter.value && tool.dataset.state !== filter.value;
  }
  document.getElementById('no-tools').hidden = tools.some(tool => !tool.hidden);
}
if (tools.length) {
  document.getElementById('filter-row').hidden = false;
  filter.addEventListener('change', filterTools);
  filterTools();
}
