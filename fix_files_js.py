import os

filepath = '/home/haha/code/Graduate_Design/web_app/templates/files.html'
with open(filepath, 'r') as f:
    html = f.read()

script_block = """
{% block scripts %}
<script>
document.addEventListener("DOMContentLoaded", function() {
    const fileListDiv = document.getElementById('file-list');

    function listFiles(path) {
        // Construct the URL safely
        let url = '/api/files';
        if (path) {
            url += '/' + encodeURIComponent(path);
        }
        
        fetch(url)
            .then(response => {
                if (!response.ok) throw new Error('Network response was not ok');
                return response.json();
            })
            .then(data => {
                let html = '<ul class="list-group list-group-flush list-group-dark text-light mt-3 border border-secondary rounded">';
                
                // Add parent directory link
                if (data.path) {
                    let parts = data.path.split('/');
                    parts.pop();
                    let parentPath = parts.join('/');
                    html += `<a href="#" class="list-group-item list-group-item-action list-group-item-dark directory-link" data-path="${parentPath}" style="background-color: var(--card-bg); color: var(--text-main);">
                                <i class="fa-solid fa-folder-open text-warning me-2"></i><strong>.. (上一级目录)</strong>
                             </a>`;
                }

                // Add subdirectories
                if (data.directories && data.directories.length > 0) {
                    data.directories.forEach(directory => {
                        let targetPath = data.path ? data.path + '/' + directory : directory;
                        html += `<a href="#" class="list-group-item list-group-item-action list-group-item-dark directory-link" data-path="${targetPath}" style="background-color: var(--card-bg); color: var(--text-main);">
                                    <i class="fa-solid fa-folder text-warning me-2"></i><span>${directory}</span>
                                 </a>`;
                    });
                }

                // Add files
                if (data.files && data.files.length > 0) {
                    data.files.forEach(file => {
                        html += `<li class="list-group-item list-group-item-dark d-flex align-items-center" style="background-color: var(--card-bg); color: var(--text-main);">
                                    <i class="fa-solid fa-file-code text-info me-3"></i><span>${file}</span>
                                 </li>`;
                    });
                }

                html += '</ul>';
                
                if((!data.directories || data.directories.length === 0) && (!data.files || data.files.length === 0) && !data.path) {
                    html = '<div class="alert alert-dark mt-3" role="alert"><i class="fa-solid fa-circle-info me-2"></i>暂无解析文件</div>';
                }

                fileListDiv.innerHTML = html;
                
                // Re-bind events to dynamically added directory links
                document.querySelectorAll('.directory-link').forEach(link => {
                    link.addEventListener('click', function(e) {
                        e.preventDefault();
                        const p = this.getAttribute('data-path');
                        listFiles(p);
                    });
                });
            })
            .catch(error => {
                console.error("Error fetching files:", error);
                fileListDiv.innerHTML = '<div class="alert alert-danger mt-3" role="alert"><i class="fa-solid fa-triangle-exclamation me-2"></i>加载解析结果失败，请刷新后重试。</div>';
            });
    }

    // Initialize list at root
    listFiles('');
});
</script>
{% endblock %}
"""

if '{% block scripts %}' not in html:
    html += "\n" + script_block
    with open(filepath, 'w') as f:
        f.write(html)
    print("Injected fetch JS into files.html")
