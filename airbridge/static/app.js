const $ = id => document.getElementById(id)
const hash = new URLSearchParams(location.hash.slice(1))
history.replaceState(null, '', '/')
if (hash.has('host')) sessionStorage.hostKey = hash.get('host')
const pending = new Map(), progress = new Map()
let busy = false, sending = false, last = ''
const auth = sessionStorage.hostKey ? {Authorization:'Bearer '+sessionStorage.hostKey} : {}
function error(e){ $('notice').textContent = e.message }
async function api(path, method='GET', body, extra={}) {
  const r = await fetch('/api/'+path,{method,body,headers:{...auth,...extra}})
  if (!r.ok) throw Error(r.status===401 || r.status===403 ?
    'Scan a fresh QR code from the PC dashboard to connect.' : 'Request failed ('+r.status+'). Check the connection or reset the session.')
  return path==='qr' ? r.blob() : r.json()
}
function upload(item){
  sending = true
  const xhr = new XMLHttpRequest()
  xhr.open('PUT','/api/upload/'+item.id)
  for(const [key,value] of Object.entries(auth)) xhr.setRequestHeader(key,value)
  xhr.upload.onprogress = e => progress.set(item.id,Math.floor(100*e.loaded/(item.size||1)))
  xhr.onloadend = () => {
    if(xhr.status!==200) error(Error('Upload failed. Check disk space and connection, then select the file again.'))
    pending.delete(item.id)
    progress.delete(item.id)
    sending=false
    refresh()
  }
  xhr.send(pending.get(item.id))
}
function element(parent,tag,text){
  const node=document.createElement(tag)
  node.textContent=text
  parent.append(node)
  return node
}
function render(s){
  const pc=s.role==='pc'
  $('title').textContent=s.paired?'Share files':'Connect your devices'
  $('badge').textContent=s.paired?'●  Connected':'Local Wi-Fi'
  $('pair').hidden=s.paired || !pc
  $('workspace').hidden=!s.paired
  $('end').hidden=!pc
  $('folder').textContent=pc?'Saving to '+s.inbox:'Keep this tab open while sending.'
  $('prompt').textContent=pc?'Send to phone':'Send to PC'
  if(!s.paired) {
    $('address').textContent=s.address+' · '+(s.seconds?'Expires in '+s.seconds+'s':'Code expired')
    $('qr').hidden=!s.seconds
    pending.clear()
    last=''
    return
  }
  for(const item of s.files) {
    if(item.status==='rejected') pending.delete(item.id)
    if(item.status==='approved' && pending.has(item.id) && !sending) upload(item)
  }
  const snapshot=JSON.stringify([s.files,[...progress]])
  if(snapshot===last) return
  last=snapshot
  const list=$('list')
  list.textContent=s.files.length?'':'No transfers yet'
  for(const item of s.files.slice().reverse()){
    const row=element(list,'div','')
    row.className='row'
    const info=element(row,'div','')
    element(info,'strong',item.name)
    const pct=progress.get(item.id)
    const status=pct!=null?pct+'%':item.status==='waiting'?'Waiting for PC approval':item.status
    element(info,'div',(item.sender==='pc'?'PC → Phone':'Phone → PC')+' · '+item.size.toLocaleString()+' bytes · '+status).className='meta'
    if(pct!=null) element(info,'progress','').value=pct/100
    if(pc && item.status==='waiting') for(const choice of ['Approve','Reject']){
      const btn=element(row,'button',choice)
      if(choice==='Reject') btn.className='secondary'
      btn.onclick=()=>api('decision/'+item.id+'/'+choice.toLowerCase(),'POST').then(refresh).catch(error)
    }
    if(!pc && item.status==='ready'){
      const a=element(row,'a','Accept & download')
      a.href='/api/download/'+item.id
      a.download=item.name
    }
  }
}
async function refresh(){
  if(busy) return
  busy=true
  try{
    const s=await api('state')
    render(s)
    if(!s.paired && s.seconds && !$('qr').src) $('qr').src=URL.createObjectURL(await api('qr'))
  }catch(e){
    $('workspace').hidden=true
    $('badge').textContent='Disconnected'
    error(e)
  }finally{busy=false}
}
async function offer(files){
  $('notice').textContent=''
  try{
    for(const file of files){
      const item=await api('offer','POST',JSON.stringify({name:file.name,size:file.size}),{'Content-Type':'application/json'})
      pending.set(item.id,file)
      refresh()
    }
  }catch(e){error(e)}
}
$('picker').onchange=e=>{offer([...e.target.files]);e.target.value=''}
$('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('active')}
$('drop').ondragleave=()=>$('drop').classList.remove('active')
$('drop').ondrop=e=>{e.preventDefault();$('drop').ondragleave();offer([...e.dataTransfer.files])}
$('reset').onclick=$('end').onclick=()=>api('reset','POST').then(()=>location.reload()).catch(error)
async function start(){
  if(hash.has('pair')) await api('pair','POST',undefined,{'X-Invite':hash.get('pair')})
  await refresh()
  setInterval(refresh,700)
}
start().catch(error)


