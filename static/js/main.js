/**
 * Smart Agricultural Disease Prediction System
 * Client-side UI interactions: drag-and-drop leaf upload, file validation,
 * image preview, loading state, and weather location helpers.
 */

document.addEventListener("DOMContentLoaded", () => {
    initLeafUpload();
    initWeatherQuickSelect();
    initDeleteConfirmations();
});

function initLeafUpload() {
    const dropzone = document.getElementById("upload-dropzone");
    const fileInput = document.getElementById("leaf-image-input");
    const previewContainer = document.getElementById("preview-container");
    const previewImg = document.getElementById("leaf-preview-img");
    const fileInfo = document.getElementById("selected-file-info");
    const clearBtn = document.getElementById("clear-image-btn");
    const errorBox = document.getElementById("upload-client-error");
    const predictBtn = document.getElementById("predict-submit-btn");
    const detectForm = document.getElementById("detect-form");
    const loadingPanel = document.getElementById("loading-indicator");

    if (!dropzone || !fileInput) {
        return;
    }

    const allowedExtensions = ["jpg", "jpeg", "png"];
    const allowedMimeTypes = ["image/jpeg", "image/png"];
    const maxBytes = 5 * 1024 * 1024; // 5 MB

    function showError(message) {
        if (!errorBox) return;
        errorBox.textContent = message;
        errorBox.classList.remove("d-none");
    }

    function clearError() {
        if (!errorBox) return;
        errorBox.textContent = "";
        errorBox.classList.add("d-none");
    }

    function resetPreview() {
        fileInput.value = "";
        if (previewImg) previewImg.src = "";
        if (previewContainer) previewContainer.classList.add("d-none");
        if (fileInfo) fileInfo.textContent = "";
        if (predictBtn) predictBtn.disabled = true;
    }

    function validateAndPreview(file) {
        clearError();
        if (!file) {
            resetPreview();
            return;
        }

        const fileName = file.name || "";
        const ext = fileName.includes(".") ? fileName.split(".").pop().toLowerCase() : "";

        if (!allowedExtensions.includes(ext) || (file.type && !allowedMimeTypes.includes(file.type))) {
            resetPreview();
            showError("Unsupported file format. Please upload a JPG, JPEG, or PNG plant leaf image.");
            return;
        }

        if (file.size > maxBytes) {
            resetPreview();
            showError("File size exceeds 5 MB. Please choose a smaller leaf image.");
            return;
        }

        if (file.size === 0) {
            resetPreview();
            showError("The selected file appears to be empty.");
            return;
        }

        const reader = new FileReader();
        reader.onload = (event) => {
            if (previewImg) previewImg.src = event.target.result;
            if (previewContainer) previewContainer.classList.remove("d-none");
            if (fileInfo) {
                const kb = (file.size / 1024).toFixed(1);
                fileInfo.textContent = `${file.name} (${kb} KB)`;
            }
            if (predictBtn) predictBtn.disabled = false;
        };
        reader.onerror = () => {
            resetPreview();
            showError("Unable to read the selected image file.");
        };
        reader.readAsDataURL(file);
    }

    dropzone.addEventListener("click", () => fileInput.click());

    dropzone.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            fileInput.click();
        }
    });

    fileInput.addEventListener("change", () => {
        const file = fileInput.files && fileInput.files[0];
        validateAndPreview(file);
    });

    ["dragenter", "dragover"].forEach((eventName) => {
        dropzone.addEventListener(eventName, (event) => {
            event.preventDefault();
            event.stopPropagation();
            dropzone.classList.add("drag-over");
        });
    });

    ["dragleave", "drop"].forEach((eventName) => {
        dropzone.addEventListener(eventName, (event) => {
            event.preventDefault();
            event.stopPropagation();
            dropzone.classList.remove("drag-over");
        });
    });

    dropzone.addEventListener("drop", (event) => {
        const droppedFiles = event.dataTransfer && event.dataTransfer.files;
        if (!droppedFiles || droppedFiles.length === 0) return;

        const dt = new DataTransfer();
        dt.items.add(droppedFiles[0]);
        fileInput.files = dt.files;
        validateAndPreview(droppedFiles[0]);
    });

    if (clearBtn) {
        clearBtn.addEventListener("click", () => {
            clearError();
            resetPreview();
        });
    }

    if (detectForm) {
        detectForm.addEventListener("submit", (event) => {
            const file = fileInput.files && fileInput.files[0];
            if (!file) {
                event.preventDefault();
                showError("Please select a leaf image before predicting.");
                return;
            }
            if (loadingPanel) loadingPanel.classList.remove("d-none");
            if (predictBtn) {
                predictBtn.disabled = true;
                predictBtn.textContent = "Analyzing Leaf...";
            }
        });
    }
}

function initWeatherQuickSelect() {
    const locationInput = document.getElementById("weather-location-input");
    const quickButtons = document.querySelectorAll("[data-quick-location]");

    if (!locationInput || quickButtons.length === 0) {
        return;
    }

    quickButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            locationInput.value = btn.getAttribute("data-quick-location") || "";
            locationInput.focus();
        });
    });
}

function initDeleteConfirmations() {
    const deleteForms = document.querySelectorAll(".confirm-delete-form");
    deleteForms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            const ok = window.confirm("Are you sure you want to delete this prediction record?");
            if (!ok) {
                event.preventDefault();
            }
        });
    });
}
