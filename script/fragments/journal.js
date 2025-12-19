// Journal fragment JS: toggles compact/large card sizes and stores preference
document.addEventListener('DOMContentLoaded', ()=>{
    const grid = document.getElementById('journalGrid');
    const btnLarge = document.getElementById('sizeLarge');
    const btnCompact = document.getElementById('sizeCompact');

    function setSize(size){
        grid.classList.remove('size-large','size-compact');
        grid.classList.add(size==='compact' ? 'size-compact' : 'size-large');
        btnLarge.classList.toggle('active', size!=='compact');
        btnCompact.classList.toggle('active', size==='compact');
        btnLarge.setAttribute('aria-pressed', String(size!=='compact'));
        btnCompact.setAttribute('aria-pressed', String(size==='compact'));
        try{ localStorage.setItem('journalCardSize', size); }catch(e){}
    }

    // load preference
    let pref = 'large';
    try{ pref = localStorage.getItem('journalCardSize') || 'large'; }catch(e){}
    setSize(pref);

    btnLarge.addEventListener('click', ()=> setSize('large'));
    btnCompact.addEventListener('click', ()=> setSize('compact'));

    // example: handle Add Trade stub
    const addBtn = document.getElementById('addTrade');
    if(addBtn){ addBtn.addEventListener('click', ()=> alert('Add trade flow not implemented in this fragment.')) }
});