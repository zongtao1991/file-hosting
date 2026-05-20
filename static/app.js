document.addEventListener('DOMContentLoaded', function() {
    const dropArea = document.getElementById('drop-area');
    const fileInput = document.getElementById('file-input');
    const selectFileBtn = document.getElementById('select-file-btn');
    const uploadProgress = document.getElementById('upload-progress');
    const uploadFilename = document.getElementById('upload-filename');
    const uploadPercentage = document.getElementById('upload-percentage');
    const progressFill = document.getElementById('progress-fill');
    const fileTable = document.getElementById('file-table');
    const fileListBody = document.getElementById('file-list-body');
    const emptyState = document.getElementById('empty-state');
    const sortBySelect = document.getElementById('sort-by');
    const sortOrderBtn = document.getElementById('sort-order');
    const confirmModal = document.getElementById('confirm-modal');
    const confirmMessage = document.getElementById('confirm-message');
    const confirmCancel = document.getElementById('confirm-cancel');
    const confirmDelete = document.getElementById('confirm-delete');
    const paginationContainer = document.getElementById('pagination');
    const prevPageBtn = document.getElementById('prev-page');
    const nextPageBtn = document.getElementById('next-page');
    const pageInfo = document.getElementById('page-info');
    const pageSizeSelect = document.getElementById('page-size-select');

    let currentSortBy = 'upload_time';
    let currentSortOrder = 'desc';
    let currentPage = 1;
    let currentPageSize = 20;
    let totalPages = 1;
    let deleteCallback = null;

    // 初始化
    loadFileList();

    // 事件监听器
    dropArea.addEventListener('dragover', handleDragOver);
    dropArea.addEventListener('dragleave', handleDragLeave);
    dropArea.addEventListener('drop', handleDrop);
    selectFileBtn.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', handleFileSelect);
    sortBySelect.addEventListener('change', handleSortChange);
    sortOrderBtn.addEventListener('click', handleSortOrderChange);
    confirmCancel.addEventListener('click', hideConfirmModal);
    prevPageBtn.addEventListener('click', goToPrevPage);
    nextPageBtn.addEventListener('click', goToNextPage);
    pageSizeSelect.addEventListener('change', handlePageSizeChange);

    // 拖拽处理函数
    function handleDragOver(e) {
        e.preventDefault();
        dropArea.classList.add('dragover');
    }

    function handleDragLeave(e) {
        e.preventDefault();
        dropArea.classList.remove('dragover');
    }

    function handleDrop(e) {
        e.preventDefault();
        dropArea.classList.remove('dragover');
        
        if (e.dataTransfer.files.length > 0) {
            uploadFiles(e.dataTransfer.files);
        }
    }

    function handleFileSelect(e) {
        if (e.target.files.length > 0) {
            uploadFiles(e.target.files);
        }
    }

    // 上传文件
    function uploadFiles(files) {
        Array.from(files).forEach(file => {
            uploadFile(file);
        });
    }

    function uploadFile(file) {
        showUploadProgress(file.name);
        
        const formData = new FormData();
        formData.append('file', file);

        const xhr = new XMLHttpRequest();
        
        xhr.upload.addEventListener('progress', function(e) {
            if (e.lengthComputable) {
                const percent = (e.loaded / e.total) * 100;
                updateProgress(percent);
            }
        });

        xhr.addEventListener('load', function() {
            if (xhr.status === 201) {
                const response = JSON.parse(xhr.responseText);
                if (response.success) {
                    updateProgress(100);
                    setTimeout(() => {
                        hideUploadProgress();
                        currentPage = 1;
                        loadFileList();
                    }, 500);
                } else {
                    alert('上传失败: ' + response.message);
                    hideUploadProgress();
                }
            } else {
                try {
                    const response = JSON.parse(xhr.responseText);
                    alert('上传失败: ' + (response.message || '未知错误'));
                } catch (e) {
                    alert('上传失败: 服务器错误');
                }
                hideUploadProgress();
            }
        });

        xhr.addEventListener('error', function() {
            alert('上传失败: 网络错误');
            hideUploadProgress();
        });

        xhr.open('POST', '/api/upload');
        xhr.send(formData);
    }

    // 进度条控制
    function showUploadProgress(filename) {
        uploadFilename.textContent = filename;
        uploadProgress.style.display = 'block';
        updateProgress(0);
    }

    function hideUploadProgress() {
        uploadProgress.style.display = 'none';
    }

    function updateProgress(percent) {
        const roundedPercent = Math.round(percent);
        uploadPercentage.textContent = roundedPercent + '%';
        progressFill.style.width = roundedPercent + '%';
    }

    // 文件列表
    function loadFileList() {
        fetch(`/api/files?sort=${currentSortBy}&order=${currentSortOrder}&page=${currentPage}&page_size=${currentPageSize}`)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    if (data.pagination) {
                        currentPage = data.pagination.page;
                        currentPageSize = data.pagination.page_size;
                        totalPages = data.pagination.total_pages;
                    }
                    renderFileList(data.files, data.pagination);
                } else {
                    console.error('加载文件列表失败:', data.message);
                }
            })
            .catch(error => {
                console.error('加载文件列表失败:', error);
            });
    }

    function renderFileList(files, paginationData) {
        fileListBody.innerHTML = '';

        if (files.length === 0 && (!paginationData || paginationData.total === 0)) {
            fileTable.style.display = 'none';
            emptyState.style.display = 'block';
            paginationContainer.style.display = 'none';
            return;
        }

        fileTable.style.display = 'table';
        emptyState.style.display = 'none';
        
        if (paginationData && paginationData.total_pages > 1) {
            paginationContainer.style.display = 'flex';
            updatePaginationUI(paginationData);
        } else {
            paginationContainer.style.display = 'none';
        }

        files.forEach(file => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><a href="/api/download/${encodeURIComponent(file.name)}" class="file-link">${file.name}</a></td>
                <td>${file.size_formatted}</td>
                <td>${file.upload_time_formatted}</td>
                <td>
                    <button class="btn-danger btn-small delete-btn" data-filename="${file.name}">删除</button>
                </td>
            `;
            
            row.querySelector('.delete-btn').addEventListener('click', function() {
                const filename = this.getAttribute('data-filename');
                showConfirmModal(filename);
            });
            
            fileListBody.appendChild(row);
        });
    }

    // 分页控制
    function updatePaginationUI(paginationData) {
        pageInfo.textContent = `第 ${paginationData.page} 页 / 共 ${paginationData.total_pages} 页 (共 ${paginationData.total} 个文件)`;
        
        prevPageBtn.disabled = paginationData.page <= 1;
        nextPageBtn.disabled = paginationData.page >= paginationData.total_pages;
        
        pageSizeSelect.value = paginationData.page_size;
    }

    function goToPrevPage() {
        if (currentPage > 1) {
            currentPage--;
            loadFileList();
        }
    }

    function goToNextPage() {
        if (currentPage < totalPages) {
            currentPage++;
            loadFileList();
        }
    }

    function handlePageSizeChange() {
        currentPageSize = parseInt(pageSizeSelect.value);
        currentPage = 1;
        loadFileList();
    }

    // 排序
    function handleSortChange() {
        currentSortBy = sortBySelect.value;
        currentPage = 1;
        loadFileList();
    }

    function handleSortOrderChange() {
        currentSortOrder = currentSortOrder === 'asc' ? 'desc' : 'asc';
        sortOrderBtn.textContent = currentSortOrder === 'asc' ? '▲ 升序' : '▼ 降序';
        currentPage = 1;
        loadFileList();
    }

    // 确认对话框
    function showConfirmModal(filename) {
        confirmMessage.textContent = `确定要删除文件 "${filename}" 吗？`;
        confirmModal.style.display = 'flex';
        
        deleteCallback = () => deleteFile(filename);
        confirmDelete.onclick = function() {
            deleteCallback();
            hideConfirmModal();
        };
    }

    function hideConfirmModal() {
        confirmModal.style.display = 'none';
        deleteCallback = null;
    }

    // 删除文件
    function deleteFile(filename) {
        fetch(`/api/files/${encodeURIComponent(filename)}`, {
            method: 'DELETE'
        })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    loadFileList();
                } else {
                    alert('删除失败: ' + data.message);
                }
            })
            .catch(error => {
                console.error('删除文件失败:', error);
                alert('删除失败: 网络错误');
            });
    }

    // 点击模态框外部关闭
    confirmModal.addEventListener('click', function(e) {
        if (e.target === confirmModal) {
            hideConfirmModal();
        }
    });
});
