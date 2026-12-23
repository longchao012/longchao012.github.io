$('#mode').textContent = '浏览器演示 · 请用虚构数据，刷新后重置'
const tickets = [{id:1,title:'月报无法导出',detail:'选择上月后，导出按钮一直置灰。',status:states[0],result:''}]
async function api(path, method='GET', data) {
  if(method==='POST') {
    const item = {...data,id:tickets.length+1,status:states[0],result:''}
    tickets.unshift(item)
    return item
  }
  if(method==='PATCH') return Object.assign(tickets.find(t=>t.id===Number(path.split('/').pop())),data)
  if(path==='/stats') return Object.fromEntries(states.map(s=>[s,tickets.filter(t=>t.status===s).length]))
  const q = new URLSearchParams(path.split('?')[1]).get('q')
  return tickets.filter(t=>t.title.includes(q)||t.detail.includes(q))
}
