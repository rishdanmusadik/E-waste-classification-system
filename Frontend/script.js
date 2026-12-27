// Upload and prediction are handled by the same-origin Flask backend.
const $ = id => document.getElementById(id);
const uploadZone = $('uploadZone');
const imageInput = $('imageInput');
const analyzeBtn = $('analyzeBtn');
const loading = $('loading');
const resultsCards = document.querySelectorAll('.results');
let selectedFile = null;
let busy = false;

$('logoutBtn').addEventListener('click', async () => {
    try {
        const response = await fetch('/logout', {
            method: 'POST', headers: {'X-Requested-With': 'XMLHttpRequest'}
        });
        if (!response.ok) throw new Error();
        location.href = '/login.html';
    } catch (_) { alert('Logout failed. Please try again.'); }
});

function hideResults() { resultsCards.forEach(card => card.classList.remove('active')); }
function choose(file) {
    if (busy || !file) return;
    if (!['image/jpeg', 'image/png'].includes(file.type) || file.size > 10 * 1024 * 1024) {
        alert('Choose a JPG or PNG image under 10 MB.');
        return;
    }
    selectedFile = file;
    hideResults();
    const reader = new FileReader();
    reader.onload = () => {
        if (selectedFile !== file) return;
        $('previewImg').src = reader.result;
        $('imagePreview').classList.add('active');
        analyzeBtn.disabled = false;
    };
    reader.readAsDataURL(file);
}
uploadZone.addEventListener('click', () => { if (!busy) imageInput.click(); });
uploadZone.addEventListener('dragover', e => { e.preventDefault(); uploadZone.classList.add('dragover'); });
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('dragover'));
uploadZone.addEventListener('drop', e => {
    e.preventDefault();
    uploadZone.classList.remove('dragover');
    choose(e.dataTransfer.files[0]);
});
imageInput.addEventListener('change', () => choose(imageInput.files[0]));
$('removeImage').addEventListener('click', () => {
    if (busy) return;
    selectedFile = null;
    imageInput.value = '';
    $('previewImg').removeAttribute('src');
    $('imagePreview').classList.remove('active');
    analyzeBtn.disabled = true;
    hideResults();
});

analyzeBtn.addEventListener('click', async () => {
    if (!selectedFile || busy) return;
    busy = true;
    analyzeBtn.disabled = true;
    loading.classList.add('active');
    hideResults();
    try {
        const body = new FormData();
        body.append('image', selectedFile);
        const response = await fetch('/predict', {
            method: 'POST', headers: {'X-Requested-With': 'XMLHttpRequest'}, body
        });
        if (response.status === 401) { location.href = '/login.html'; return; }
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Analysis failed.');
        $('categoryResult').textContent = data.category;
        const confidence = Math.max(0, Math.min(100, Number(data.confidence) || 0));
        $('confidenceText').textContent = confidence + '%';
        $('confidenceFill').style.width = confidence + '%';
        $('classificationCard').classList.add('active');
        if (data.category === 'Not an E-Waste Item') return;
        $('materialsCard').classList.add('active');
        $('recommendationsCard').classList.add('active');
        const list = $('materialsList');
        list.replaceChildren();
        for (const material of data.materials || []) {
            const item = document.createElement('div');
            item.className = 'material-item';
            item.textContent = material;
            list.append(item);
        }
        if (!list.childNodes.length) list.textContent = 'No reference material profile available.';
        $('totalValue').textContent = data.estimated_value == null ? 'Unavailable' : '₹' + data.estimated_value.toFixed(2);
        const recommendations = $('recommendationsList');
        recommendations.replaceChildren();
        for (const rec of data.recommendations || []) {
            const item = document.createElement('div');
            item.className = 'recommendation';
            item.textContent = rec.name;
            recommendations.append(item);
        }
    } catch (error) {
        alert(error.message || 'Server not responding.');
    } finally {
        busy = false;
        loading.classList.remove('active');
        analyzeBtn.disabled = !selectedFile;
    }
});
