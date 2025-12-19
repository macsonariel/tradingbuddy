// Manages market-analysis panel visibility, grid toggling, and exposes window.marketAnalysis API
(function(){
    let currentGridLayout = 1;

    function ensureCss(){
        const href = '../../css/dashboard/fragments/market-analysis-panel.css';
        if(!document.querySelector('link[data-market-analysis]')){
            const link = document.createElement('link');
            link.rel = 'stylesheet';
            link.href = href;
            link.setAttribute('data-market-analysis','1');
            document.head.appendChild(link);
        }
    }

    async function loadFragment(){
        // Panel is now embedded directly in market-chart.html
        // Just mark as loaded and hook up close button and grid toggles
        const container = document.getElementById('marketAnalysisContainer');
        if(!container) return;
        
        container.dataset.loaded = '1';

        // Hook up close button
        const closeBtn = container.querySelector('.close-analysis-btn');
        if(closeBtn){
            closeBtn.addEventListener('click', ()=> window.marketAnalysis && window.marketAnalysis.hidePanel());
        }

        // Hook up grid toggle buttons
        const gridToggles = container.querySelectorAll('.grid-toggle-btn');
        gridToggles.forEach(btn => {
            btn.addEventListener('click', (e) => {
                const gridNum = parseInt(e.target.dataset.grid, 10);
                switchGridLayout(gridNum);
            });
        });

        // Panel should remain hidden until showPanel is called
        const panel = container.querySelector('.market-analysis-panel');
        if(panel) panel.style.display = 'none';
    }

    function switchGridLayout(gridNum) {
        currentGridLayout = gridNum;
        
        // Update button states
        const gridToggles = document.querySelectorAll('.grid-toggle-btn');
        gridToggles.forEach(btn => {
            btn.classList.remove('active');
            if(parseInt(btn.dataset.grid, 10) === gridNum) {
                btn.classList.add('active');
            }
        });

        // Show/hide grid containers
        const gridLayout1 = document.getElementById('gridLayout1');
        const gridLayout2 = document.getElementById('gridLayout2');
        
        if(gridLayout1) {
            if(gridNum === 1) {
                gridLayout1.classList.add('active');
            } else {
                gridLayout1.classList.remove('active');
            }
        }
        
        if(gridLayout2) {
            if(gridNum === 2) {
                gridLayout2.classList.add('active');
            } else {
                gridLayout2.classList.remove('active');
            }
        }
    }

    function showPanel(){
        const panel = document.getElementById('marketAnalysisPanel');
        if(panel){ panel.style.display = 'block'; }
    }

    function hidePanel(){
        const panel = document.getElementById('marketAnalysisPanel');
        if(panel){ panel.style.display = 'none'; }
    }

    function togglePanel(){
        const panel = document.getElementById('marketAnalysisPanel');
        if(!panel) return;
        panel.style.display = (panel.style.display==='none' || panel.style.display==='') ? 'block' : 'none';
    }

    // expose API
    window.marketAnalysis = { load: loadFragment, showPanel, hidePanel, togglePanel, switchGridLayout };

    // Initialize when DOM is ready or immediately if already loaded
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', ()=>{
            ensureCss();
            loadFragment();
        });
    } else {
        ensureCss();
        loadFragment();
    }
})();
