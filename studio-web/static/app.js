// App JS for Threads TikTok Studio Pro - Zero-Effort Tree Automation & Batch Multi-Upload
// Hỗ trợ chỉnh sửa trực tiếp nội dung văn bản AI OCR & Khóa chống click spam

let presets = {};
let bgmAudio = document.getElementById("bgmAudioPlayer");
let isBgmPlaying = false;
let isRendering = false;

// Trạng thái Cây hội thoại (Tree State)
const state = {
  topic: {
    file: null,
    text: "",
    thumbUrl: ""
  },
  comments: []
};

let commentSeq = 0;
let replySeq = 0;

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

let allMemesCatalog = [];
let allMemeCategories = [];

async function loadMemesCatalog() {
  try {
    const res = await fetch("/api/memes-catalog");
    const data = await res.json();
    allMemesCatalog = data.memes || [];
    allMemeCategories = data.categories || [];
  } catch (err) {
    console.warn("Lỗi tải catalog memes:", err);
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  await loadPresets();
  await loadMemesCatalog();
  setupTopicDropzone();
  setupTopicVideoDropzone();
  setupBatchDropzone();
  setupOptions();
  setupFormSubmit();
  setupActionButtons();
  setupReRenderButton();
  setupCancelButton();
  setupMemeTrainingUI();
  setupMiniShowUI();
  renderTree();
});

// ============================================================================
// 1. TẢI CẤU HÌNH & TÙY CHỌN (PRESETS)
// ============================================================================
async function loadPresets() {
  try {
    const res = await fetch("/api/presets");
    presets = await res.json();

    // Render Category Pills
    const catContainer = document.getElementById("categoryPills");
    catContainer.innerHTML = "";
    presets.categories.forEach((cat, idx) => {
      const pill = document.createElement("div");
      pill.className = `category-pill ${idx === 0 ? "active" : ""}`;
      pill.textContent = cat.name;
      pill.addEventListener("click", () => {
        document.querySelectorAll(".category-pill").forEach(p => p.classList.remove("active"));
        pill.classList.add("active");
        if (cat.recommended_bgm) {
          document.getElementById("bgmSelect").value = cat.recommended_bgm;
        }
        if (cat.recommended_bg) {
          document.getElementById("bgSelect").value = cat.recommended_bg;
        }
      });
      catContainer.appendChild(pill);
    });

    // Render BGM Select
    const bgmSelect = document.getElementById("bgmSelect");
    bgmSelect.innerHTML = "";
    presets.music.forEach(m => {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = m.name;
      bgmSelect.appendChild(opt);
    });

    // Render Background Select
    const bgSelect = document.getElementById("bgSelect");
    bgSelect.innerHTML = "";
    presets.backgrounds.forEach(bg => {
      const opt = document.createElement("option");
      opt.value = bg.id;
      opt.textContent = bg.name;
      bgSelect.appendChild(opt);
    });

  } catch (err) {
    console.error("Lỗi tải presets:", err);
  }
}

function setupOptions() {
  // BGM Preview
  const btnPreviewBgm = document.getElementById("btnPreviewBgm");
  const bgmPlayIcon = document.getElementById("bgmPlayIcon");
  btnPreviewBgm.addEventListener("click", () => {
    if (isBgmPlaying) {
      bgmAudio.pause();
      isBgmPlaying = false;
      bgmPlayIcon.textContent = "▶️";
    } else {
      const bgmVal = document.getElementById("bgmSelect").value;
      bgmAudio.src = `/assets/music/${bgmVal}`;
      bgmAudio.volume = 0.5;
      bgmAudio.play();
      isBgmPlaying = true;
      bgmPlayIcon.textContent = "⏹️";
      bgmAudio.onended = () => {
        isBgmPlaying = false;
        bgmPlayIcon.textContent = "▶️";
      };
    }
  });

  // BGM Volume Slider
  const bgmVolume = document.getElementById("bgmVolume");
  const bgmVolumeLabel = document.getElementById("bgmVolumeLabel");
  bgmVolume.addEventListener("input", (e) => {
    const val = e.target.value;
    let desc = "Êm dịu";
    if (val > -18) desc = "Rõ nét";
    if (val < -25) desc = "Thì thầm";
    bgmVolumeLabel.textContent = `${val} dB (${desc})`;
  });

  // Nút áp dụng lại gợi ý tình huống AI (Nhạc + Nền)
  const btnReapplyAi = document.getElementById("btnReapplyAiRec");
  if (btnReapplyAi) {
    btnReapplyAi.addEventListener("click", () => {
      if (lastAiSituationRec) {
        applyAiSituationRecommendation(lastAiSituationRec, true);
      }
    });
  }

  // Tải & Lưu Video Nền Theo Chủ Đề (Background Theme Fetcher)
  const bgThemeSelect = document.getElementById("bgThemeSelect");
  const bgCustomInput = document.getElementById("bgCustomInput");
  const btnDownloadBg = document.getElementById("btnDownloadBg");
  const bgDownloadMsg = document.getElementById("bgDownloadMsg");

  if (bgThemeSelect) {
    bgThemeSelect.addEventListener("change", () => {
      const val = bgThemeSelect.value;
      if (val === "custom") {
        bgCustomInput.style.display = "block";
        bgCustomInput.placeholder = "Nhập từ khóa (vd: anime lofi room, xe đua f1, mèo con)...";
      } else if (val === "url") {
        bgCustomInput.style.display = "block";
        bgCustomInput.placeholder = "Dán link Shorts/TikTok...";
      } else {
        bgCustomInput.style.display = "none";
      }
    });
  }

  if (btnDownloadBg) {
    btnDownloadBg.addEventListener("click", async () => {
      const theme = bgThemeSelect.value;
      let keyword = "";
      let url = "";
      if (theme === "custom") {
        keyword = bgCustomInput.value.trim();
        if (!keyword) {
          alert("Vui lòng nhập từ khóa tìm kiếm nền!");
          bgCustomInput.focus();
          return;
        }
      } else if (theme === "url") {
        url = bgCustomInput.value.trim();
        if (!url) {
          alert("Vui lòng dán link video!");
          bgCustomInput.focus();
          return;
        }
      }

      btnDownloadBg.disabled = true;
      btnDownloadBg.textContent = "⏳ Đang tải...";
      bgDownloadMsg.style.display = "block";
      bgDownloadMsg.style.color = "#38bdf8";
      bgDownloadMsg.textContent = "AI đang tìm & tải video chuẩn dọc 9:16 về kho... (10 - 20s)";

      try {
        const res = await fetch("/api/backgrounds/download", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ theme, keyword, url })
        });

        if (!res.ok) {
          const err = await res.json();
          throw new Error(err.detail || "Không thể tải video nền");
        }

        const data = await res.json();
        const newBg = data.new_bg;
        const allBgs = data.all_backgrounds;

        // Cập nhật dropdown bgSelect
        const bgSelect = document.getElementById("bgSelect");
        bgSelect.innerHTML = "";
        allBgs.forEach(bg => {
          const opt = document.createElement("option");
          opt.value = bg.id;
          opt.textContent = bg.name;
          bgSelect.appendChild(opt);
        });

        // Tự động chọn video vừa tải
        bgSelect.value = newBg.id;

        bgDownloadMsg.style.color = "#22c55e";
        bgDownloadMsg.innerHTML = `✅ <strong>Đã tải & lưu vào kho thành công!</strong><br>${escapeHtml(newBg.name)}`;

      } catch (err) {
        bgDownloadMsg.style.color = "#ef4444";
        bgDownloadMsg.textContent = "❌ Lỗi: " + err.message;
      } finally {
        btnDownloadBg.disabled = false;
        btnDownloadBg.textContent = "⚡ Tải & Lưu";
      }
    });
  }
}

// ============================================================================
// 2. ROOT TOPIC DROPZONE (VỚI Ô CHỈNH SỬA TEXT THỜI GIAN THỰC)
// ============================================================================
function setupTopicDropzone() {
  const dropzone = document.getElementById("topicDropzone");
  const fileInput = document.getElementById("topicFileInput");
  const previewCard = document.getElementById("topicPreviewCard");
  const topicThumb = document.getElementById("topicThumb");
  const topicTextArea = document.getElementById("topicTextArea");
  const topicBadge = document.getElementById("topicBadge");
  const btnChange = document.getElementById("btnChangeTopic");
  const btnTestVoice = document.getElementById("btnTestTopicVoice");

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
      handleTopicFile(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
      handleTopicFile(e.target.files[0]);
    }
  });

  btnChange.addEventListener("click", () => {
    fileInput.value = "";
    state.topic.file = null;
    state.topic.text = "";
    if (topicTextArea) topicTextArea.value = "";
    previewCard.style.display = "none";
    dropzone.style.display = "block";
    topicBadge.style.display = "none";
  });

  if (topicTextArea) {
    topicTextArea.addEventListener("input", (e) => {
      state.topic.text = e.target.value;
      triggerAiSituationAnalysis();
    });
  }

  btnTestVoice.addEventListener("click", () => {
    const liveText = topicTextArea ? topicTextArea.value : state.topic.text;
    testVoice(liveText, document.getElementById("voiceSelect").value);
  });

  async function handleTopicFile(file) {
    state.topic.file = file;
    state.topic.thumbUrl = URL.createObjectURL(file);
    topicThumb.src = state.topic.thumbUrl;

    dropzone.style.display = "none";
    previewCard.style.display = "flex";
    if (topicTextArea) {
      topicTextArea.value = "🔍 AI đang quét chữ từ ảnh...";
      topicTextArea.disabled = true;
    }

    try {
      const fd = new FormData();
      fd.append("image", file);
      fd.append("kind", "topic");
      const res = await fetch("/api/auto-ocr", { method: "POST", body: fd });
      const data = await res.json();
      state.topic.text = data.main_text || "Chủ đề Threads";
      if (data.parent_thumb) {
        state.topic.thumbUrl = data.parent_thumb;
        topicThumb.src = data.parent_thumb;
      }
      if (topicTextArea) {
        topicTextArea.value = state.topic.text;
        topicTextArea.disabled = false;
      }
      topicBadge.style.display = "inline-flex";
      triggerAiSituationAnalysis();
    } catch (err) {
      if (topicTextArea) {
        topicTextArea.value = "Chủ đề Threads";
        topicTextArea.disabled = false;
      }
      triggerAiSituationAnalysis();
    }
  }
}

// ============================================================================
// 2B. VIDEO MINH HỌA SAU TOPIC (HIỂN THỊ 3S TÙY CHỌN)
// ============================================================================
let topicVideoFile = null;

function setupTopicVideoDropzone() {
  const dropzone = document.getElementById("topicVideoDropzone");
  const fileInput = document.getElementById("topicVideoFileInput");
  const previewCard = document.getElementById("topicVideoPreviewCard");
  const videoPlayer = document.getElementById("topicVideoPreviewPlayer");
  const filenameLabel = document.getElementById("topicVideoFilename");
  const btnRemove = document.getElementById("btnRemoveTopicVideo");

  if (!dropzone || !fileInput) return;

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropzone.style.borderColor = "#38bdf8";
    dropzone.style.background = "rgba(56, 189, 248, 0.12)";
  });
  dropzone.addEventListener("dragleave", (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropzone.style.borderColor = "rgba(99, 102, 241, 0.45)";
    dropzone.style.background = "rgba(15, 23, 42, 0.45)";
  });
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropzone.style.borderColor = "rgba(99, 102, 241, 0.45)";
    dropzone.style.background = "rgba(15, 23, 42, 0.45)";
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleTopicVideoFile(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleTopicVideoFile(e.target.files[0]);
    }
  });

  if (btnRemove) {
    btnRemove.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      topicVideoFile = null;
      fileInput.value = "";
      videoPlayer.src = "";
      previewCard.style.display = "none";
      dropzone.style.display = "block";
    });
  }

  function handleTopicVideoFile(file) {
    if (!file) return;
    const isVid = file.type.startsWith("video/") || /\.(mp4|mov|webm|mkv|avi|m4v)$/i.test(file.name);
    if (!isVid) {
      alert("Vui lòng chỉ chọn file video (.mp4, .mov, .webm)!");
      return;
    }
    topicVideoFile = file;
    filenameLabel.textContent = file.name;
    try {
      videoPlayer.src = URL.createObjectURL(file);
      videoPlayer.play().catch(() => {});
    } catch (err) {
      console.warn("Lỗi tạo preview video:", err);
    }
    dropzone.style.display = "none";
    previewCard.style.display = "flex";
    console.log("✅ Đã nạp thành công video minh họa sau Topic:", file.name, (file.size / 1024 / 1024).toFixed(2), "MB");
  }
}

// ============================================================================
// 3. BATCH MULTI-UPLOAD DROPZONE (CHỌN NHIỀU FILE CÙNG LÚC)
// ============================================================================
function setupBatchDropzone() {
  const batchBox = document.getElementById("batchDropzone");
  const batchInput = document.getElementById("batchFileInput");
  const loadingIndicator = document.getElementById("batchLoadingIndicator");
  const loadingText = document.getElementById("batchLoadingText");
  const countBadge = document.getElementById("batchCountBadge");

  batchBox.addEventListener("dragover", (e) => {
    e.preventDefault();
    batchBox.classList.add("dragover");
  });
  batchBox.addEventListener("dragleave", () => batchBox.classList.remove("dragover"));
  batchBox.addEventListener("drop", (e) => {
    e.preventDefault();
    batchBox.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
      handleBatchFiles(Array.from(e.dataTransfer.files));
    }
  });

  batchInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
      handleBatchFiles(Array.from(e.target.files));
    }
  });

  async function handleBatchFiles(files) {
    if (!files || files.length === 0) return;

    // Sắp xếp tự nhiên chính xác thứ tự (1, 2, 3... và tự động để 'ảnh cuối' ở cuối cùng)
    files.sort((a, b) => {
      const aName = a.name.toLowerCase();
      const bName = b.name.toLowerCase();
      const aIsEnd = aName.includes("cuoi") || aName.includes("cuối") || aName.includes("end");
      const bIsEnd = bName.includes("cuoi") || bName.includes("cuối") || bName.includes("end");
      if (aIsEnd && !bIsEnd) return 1;
      if (!aIsEnd && bIsEnd) return -1;
      return a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: "base" });
    });

    loadingIndicator.style.display = "block";
    loadingText.textContent = `🤖 Đang phân tích ${files.length} ảnh (Cam kết dùng 100% tất cả các ảnh, không bỏ sót ảnh nào)...`;

    try {
      const fd = new FormData();
      for (const f of files) {
        fd.append("images", f);
      }

      const res = await fetch("/api/auto-ocr-batch", {
        method: "POST",
        body: fd
      });
      const data = await res.json();
      const results = data.results || [];

      // Nếu hiện tại chỉ có các nhánh rỗng ban đầu -> Xóa đi để nạp ảnh mới
      const hasRealComments = state.comments.some(c => c.file != null || c.parent_crop_path);
      if (!hasRealComments) {
        state.comments = [];
      }

      // Nạp kết quả đã phân tách vào cây
      results.forEach((r) => {
        commentSeq++;
        const cId = `c_${commentSeq}`;
        const replies = (r.formatted_replies || []).map((rep) => {
          replySeq++;
          return {
            id: `r_${cId}_${replySeq}`,
            file: null,
            reply_img: rep.reply_img,
            thumbUrl: rep.reply_thumb,
            text: rep.text || ""
          };
        });

        const commentNode = {
          id: cId,
          file: null,
          parent_crop_path: r.parent_crop_path,
          thumbUrl: r.parent_thumb,
          text: r.main_text || "",
          card_type: r.card_type,
          hasReply: r.has_reply,
          replies: replies
        };
        state.comments.push(commentNode);
      });

      countBadge.style.display = "inline-flex";
      countBadge.textContent = `${state.comments.length} bình luận`;
      renderTree();
      triggerAiSituationAnalysis();

    } catch (err) {
      console.error("Lỗi batch upload:", err);
      alert("Lỗi phân tích ảnh hàng loạt: " + err.message);
    } finally {
      loadingIndicator.style.display = "none";
      batchInput.value = "";
    }
  }
}

// ============================================================================
// 4. TREE HIERARCHY MANAGER (BÌNH LUẬN & REPLIES VỚI Ô CHỈNH SỬA TEXT)
// ============================================================================
function addCommentNode() {
  commentSeq++;
  const cId = `c_${commentSeq}`;
  const commentNode = {
    id: cId,
    file: null,
    parent_crop_path: null,
    text: "",
    thumbUrl: "",
    replies: []
  };
  
  // Tự động gắn sẵn 1 ô Reply con cho mỗi comment
  addReplyNode(commentNode);
  state.comments.push(commentNode);
  renderTree();
}

function addReplyNode(commentNode) {
  replySeq++;
  const rId = `r_${commentNode.id}_${replySeq}`;
  commentNode.replies.push({
    id: rId,
    file: null,
    reply_img: null,
    text: "",
    thumbUrl: ""
  });
}

function removeCommentNode(cId) {
  state.comments = state.comments.filter(c => c.id !== cId);
  updateCountBadge();
  renderTree();
}

function removeReplyNode(commentNode, rId) {
  commentNode.replies = commentNode.replies.filter(r => r.id !== rId);
  renderTree();
}

function removeReplyNodeById(cId, rId) {
  const c = state.comments.find(item => item.id === cId);
  if (c) removeReplyNode(c, rId);
}

function updateCountBadge() {
  const countBadge = document.getElementById("batchCountBadge");
  const btnClear = document.getElementById("btnClearAllComments");
  const count = state.comments.filter(c => c.file != null || c.parent_crop_path).length;
  if (count > 0) {
    countBadge.style.display = "inline-flex";
    countBadge.textContent = `${count} ảnh bình luận`;
    if (btnClear) btnClear.style.display = "inline-flex";
  } else {
    countBadge.style.display = "none";
    if (btnClear) btnClear.style.display = "none";
  }
}

function setupActionButtons() {
  const btnAdd = document.getElementById("btnAddComment");
  if (btnAdd) {
    btnAdd.addEventListener("click", () => {
      addCommentNode();
    });
  }

  const btnClearAll = document.getElementById("btnClearAllComments");
  if (btnClearAll) {
    btnClearAll.addEventListener("click", () => {
      state.comments = [];
      updateCountBadge();
      renderTree();
    });
  }
}

function renderTree() {
  const container = document.getElementById("treeBranches");
  container.innerHTML = "";

  if (state.comments.length === 0) {
    container.innerHTML = `
      <div style="text-align: center; padding: 26px 16px; border: 1.5px dashed rgba(255, 255, 255, 0.1); border-radius: 12px; color: var(--text-dim); font-size: 0.9rem; background: rgba(255, 255, 255, 0.01);">
        📂 Chưa có ảnh bình luận nào. Hãy kéo thả các ảnh vào <strong>Nơi 2</strong> ở trên!
      </div>
    `;
    return;
  }

  state.comments.forEach((c, cIdx) => {
    const branchEl = document.createElement("div");
    branchEl.className = "tree-branch";
    branchEl.id = `branch_${c.id}`;

    // Header của Comment cha
    const headerEl = document.createElement("div");
    headerEl.className = "tree-branch-header";
    headerEl.innerHTML = `
      <span class="tree-branch-title">💬 BÌNH LUẬN #${cIdx + 1}</span>
      <button type="button" class="btn-icon btn-icon-danger" onclick="removeCommentNode('${c.id}')" title="Xóa bình luận này">✕ Xóa nhánh</button>
    `;
    branchEl.appendChild(headerEl);

    // Dropzone / Preview của Comment cha
    const cDropzoneContainer = document.createElement("div");
    cDropzoneContainer.innerHTML = renderDropzoneHtml(
      c,
      `Kéo thả ảnh Bình Luận #${cIdx + 1} vào đây (AI tự đọc chữ)`,
      "Chụp ảnh bình luận trên Threads"
    );
    branchEl.appendChild(cDropzoneContainer);

    // Nhánh các Reply con
    const repliesContainer = document.createElement("div");
    repliesContainer.className = "tree-replies-list";

    c.replies.forEach((r, rIdx) => {
      const replyItem = document.createElement("div");
      replyItem.className = "tree-reply-item";
      replyItem.innerHTML = `
        <div class="tree-reply-header">
          <span class="tree-reply-title">↳ PHẢN HỒI (REPLY #${rIdx + 1})</span>
          <div style="display: flex; gap: 8px; align-items: center;">
            ${(r.file == null && !r.reply_img) ? `<span class="tree-reply-badge-skip">💡 Để trống AI tự bỏ qua</span>` : `<span class="drop-status-pill" style="color: #a855f7; background: rgba(168, 85, 247, 0.15); font-size: 0.72rem;">✨ Giọng đối đáp Nữ/Nam</span>`}
            <button type="button" class="btn-icon btn-icon-danger" style="padding: 2px 6px; font-size: 0.75rem;" onclick="removeReplyNodeById('${c.id}', '${r.id}')" title="Xóa phản hồi này">✕</button>
          </div>
        </div>
        ${renderDropzoneHtml(
          r,
          `↳ Thả ảnh Reply #${rIdx + 1} vào đây (Để trống AI tự bỏ qua)`,
          "Ảnh đối đáp / phản hồi cho bình luận trên"
        )}
      `;
      repliesContainer.appendChild(replyItem);
    });

    // Nút thêm nhánh Reply cho comment này
    const btnAddReply = document.createElement("button");
    btnAddReply.type = "button";
    btnAddReply.className = "btn-add-reply";
    btnAddReply.innerHTML = "<span>➕</span> Thêm nhánh Reply cho bình luận này";
    btnAddReply.addEventListener("click", () => {
      addReplyNode(c);
      renderTree();
    });
    repliesContainer.appendChild(btnAddReply);

    branchEl.appendChild(repliesContainer);
    container.appendChild(branchEl);
  });

  // Gắn sự kiện Drag/Drop & Đồng bộ Textarea cho toàn bộ elements vừa render
  attachDropzoneEvents();
}

function renderDropzoneHtml(item, placeholderText, hintText) {
  const hasContent = item.file != null || item.parent_crop_path || item.reply_img;
  if (!hasContent) {
    return `
      <div class="dropzone-box" data-id="${item.id}">
        <input type="file" accept="image/*" class="slot-file-input" data-id="${item.id}">
        <div class="drop-icon" style="font-size: 1.4rem;">📷</div>
        <div class="drop-text" style="font-size: 0.85rem;">${placeholderText}</div>
        <div class="drop-hint">${hintText}</div>
      </div>
    `;
  } else {
    const hasAutoSplit = item.hasReply || (item.replies && item.replies.length > 0);
    const replyCount = (item.replies && item.replies.length > 0) ? item.replies.length : (item.replyText ? 1 : 0);
    const safeText = escapeHtml(item.text || '');
    return `
      <div class="drop-preview-card" data-id="${item.id}">
        <img src="${item.thumbUrl}" class="drop-thumbnail" alt="Thumb">
        <div class="drop-info">
          <div style="display: flex; gap: 6px; align-items: center; flex-wrap: wrap;">
            <span class="drop-status-pill">✅ AI đã đọc nội dung</span>
            ${hasAutoSplit ? `<span class="drop-status-pill" style="color: #38bdf8; background: rgba(56, 189, 248, 0.15);">✂️ Tự động chia nhỏ: 1 Comment + ${replyCount} Reply</span>` : `<span class="drop-status-pill" style="color: #94a3b8; background: rgba(255, 255, 255, 0.08);">📌 Bình luận đơn</span>`}
          </div>
          <div class="editable-text-wrapper">
            <div class="editable-text-header">
              <span class="editable-text-label">✏️ Chỉnh sửa nội dung đọc (AI sẽ đọc chuẩn theo chữ này):</span>
            </div>
            <textarea class="editable-card-text" data-id="${item.id}" rows="2" placeholder="Chỉnh sửa nội dung đọc của thẻ này...">${safeText}</textarea>
          </div>
        </div>
        <div class="drop-actions">
          <button type="button" class="btn-icon" onclick="testItemVoice('${item.id}')" title="Nghe thử giọng">
            🔊 Nghe thử
          </button>
          <button type="button" class="btn-icon btn-icon-danger" onclick="clearItemFile('${item.id}')" title="Bỏ ảnh này">
            ✕ Bỏ ảnh
          </button>
        </div>
      </div>
    `;
  }
}

function attachDropzoneEvents() {
  // Gắn sự kiện drag & drop cho các ô trống
  document.querySelectorAll(".dropzone-box[data-id]").forEach(box => {
    const id = box.dataset.id;
    const input = box.querySelector("input[type='file']");

    box.addEventListener("dragover", (e) => {
      e.preventDefault();
      box.classList.add("dragover");
    });
    box.addEventListener("dragleave", () => box.classList.remove("dragover"));
    box.addEventListener("drop", (e) => {
      e.preventDefault();
      box.classList.remove("dragover");
      if (e.dataTransfer.files.length > 0) {
        handleItemFile(id, e.dataTransfer.files[0]);
      }
    });

    input.addEventListener("change", (e) => {
      if (e.target.files.length > 0) {
        handleItemFile(id, e.target.files[0]);
      }
    });
  });

  // Gắn sự kiện input để đồng bộ thời gian thực cho các ô textarea chỉnh sửa văn bản
  document.querySelectorAll(".editable-card-text[data-id]").forEach(textarea => {
    textarea.addEventListener("input", (e) => {
      const id = textarea.dataset.id;
      const match = findNodeById(id);
      if (match) {
        match.node.text = e.target.value;
        triggerAiSituationAnalysis();
      }
    });
  });
}

function findNodeById(id) {
  for (let c of state.comments) {
    if (c.id === id) return { node: c, isReply: false, parent: null };
    for (let r of c.replies) {
      if (r.id === id) return { node: r, isReply: true, parent: c };
    }
  }
  return null;
}

async function handleItemFile(id, file) {
  const match = findNodeById(id);
  if (!match) return;

  const node = match.node;
  node.file = file;
  node.thumbUrl = URL.createObjectURL(file);
  node.text = "Đang quét chữ...";
  renderTree();

  try {
    const fd = new FormData();
    fd.append("image", file);
    fd.append("kind", match.isReply ? "reply" : "comment");
    const res = await fetch("/api/auto-ocr", { method: "POST", body: fd });
    const data = await res.json();
    node.text = data.main_text || "Bình luận Threads";
    node.hasReply = Boolean(data.has_reply);
    node.replyText = data.reply_text || "";
    if (data.parent_thumb) node.thumbUrl = data.parent_thumb;
    if (data.parent_crop_path) node.parent_crop_path = data.parent_crop_path;

    // Nếu ảnh có nhiều reply mà thả vào ô comment chính -> Tự động nạp các reply vào nhánh
    if (!match.isReply && data.formatted_replies && data.formatted_replies.length > 0) {
      node.replies = data.formatted_replies.map(rep => {
        replySeq++;
        return {
          id: `r_${node.id}_${replySeq}`,
          file: null,
          reply_img: rep.reply_img,
          thumbUrl: rep.reply_thumb,
          text: rep.text || ""
        };
      });
    }

    updateCountBadge();
    renderTree();
  } catch (err) {
    node.text = "Bình luận";
    renderTree();
  }
}

function clearItemFile(id) {
  const match = findNodeById(id);
  if (!match) return;

  if (match.isReply) {
    match.node.file = null;
    match.node.reply_img = null;
    match.node.text = "";
    match.node.thumbUrl = "";
  } else {
    match.node.file = null;
    match.node.parent_crop_path = null;
    match.node.text = "";
    match.node.thumbUrl = "";
    match.node.replies = [];
  }
  updateCountBadge();
  renderTree();
}

// ============================================================================
// 5. PREVIEW GIỌNG ĐỌC AI
// ============================================================================
async function testVoice(text, voice) {
  if (!text || text.trim().length === 0) {
    alert("Văn bản đang rỗng hoặc chưa nhận diện xong.");
    return;
  }
  try {
    const res = await fetch("/api/preview-voice", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: text.trim(),
        voice: voice || document.getElementById("voiceSelect")?.value || "vi-VN-HoaiMyNeural",
        rate: document.getElementById("voiceRate").value
      })
    });
    const data = await res.json();
    if (data.audio_url) {
      const aud = new Audio(data.audio_url);
      aud.play();
    }
  } catch (err) {
    alert("Không thể phát thử giọng đọc: " + err);
  }
}

function testItemVoice(id) {
  const match = findNodeById(id);
  if (!match) return;

  // Đọc giá trị trực tiếp từ ô textarea chỉnh sửa nếu có
  const textarea = document.querySelector(`.editable-card-text[data-id="${id}"]`);
  if (textarea) {
    match.node.text = textarea.value;
  }

  const mainVoice = document.getElementById("voiceSelect").value;
  const oppositeVoice = mainVoice.includes("NamMinh") ? "vi-VN-HoaiMyNeural" : "vi-VN-NamMinhNeural";
  
  let voiceToUse = mainVoice;
  if (match.isReply) {
    const rIdx = match.parent.replies.findIndex(r => r.id === id);
    voiceToUse = (rIdx % 2 === 0) ? oppositeVoice : mainVoice;
  }
  testVoice(match.node.text, voiceToUse);
}

// ============================================================================
// 6. SUBMIT TẠO VIDEO (CHỐNG CLICK SPAM & ĐỒNG BỘ NỘI DUNG ĐÃ CHỈNH SỬA)
// ============================================================================
function setupFormSubmit() {
  const form = document.getElementById("treeVideoForm");
  const progressBox = document.getElementById("progressBox");
  const progressStatus = document.getElementById("progressStatus");
  const progressPct = document.getElementById("progressPct");
  const progressBarFill = document.getElementById("progressBarFill");
  const progressSub = document.getElementById("progressSub");
  const resultBox = document.getElementById("resultBox");
  const finalVideoPlayer = document.getElementById("finalVideoPlayer");
  const btnDownloadVideo = document.getElementById("btnDownloadVideo");
  const btnSubmit = document.getElementById("btnSubmit");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    // 0. CHỐNG CLICK SPAM TUYỆT ĐỐI
    if (isRendering) {
      console.warn("Render đang chạy, ngăn chặn click spam!");
      return;
    }

    // 1. Kiểm tra ảnh Topic
    if (!state.topic.file) {
      alert("Vui lòng thả ít nhất 1 ảnh Chủ đề (Topic) tại Nơi 1!");
      return;
    }

    // 2. Đồng bộ toàn bộ nội dung từ các ô textarea đã chỉnh sửa
    const topicTextarea = document.getElementById("topicTextArea");
    if (topicTextarea && topicTextarea.value.trim()) {
      state.topic.text = topicTextarea.value.trim();
    }
    document.querySelectorAll(".editable-card-text[data-id]").forEach(tx => {
      const m = findNodeById(tx.dataset.id);
      if (m && tx.value.trim()) {
        m.node.text = tx.value.trim();
      }
    });

    // 3. Lọc comment hợp lệ
    const validComments = state.comments.filter(c => c.file != null || c.parent_crop_path);
    if (validComments.length === 0) {
      alert("Vui lòng kéo thả ít nhất 1 ảnh Bình luận (Comment) tại Nơi 2!");
      return;
    }

    // Khóa trạng thái và vô hiệu hóa nút submit (Chặn spam)
    isRendering = true;
    btnSubmit.disabled = true;
    btnSubmit.classList.add("btn-disabled-spam");
    btnSubmit.innerHTML = "<span>⏳</span><span>ĐANG XỬ LÝ... VUI LÒNG KHÔNG SPAM CLICK</span>";

    // Xây dựng manifest dạng cây
    const treeManifest = [];
    const formData = new FormData();

    // Topic
    formData.append("topic_image", state.topic.file);
    formData.append("topic_text", state.topic.text);
    if (topicVideoFile) {
      formData.append("topic_video", topicVideoFile);
      const durVal = document.getElementById("topicVideoDurationSelect") ? document.getElementById("topicVideoDurationSelect").value : "3.0";
      formData.append("topic_video_duration", durVal);
    }

    validComments.forEach((c, cIdx) => {
      const cKey = `c_${cIdx}`;
      if (c.file) {
        formData.append(cKey, c.file);
      }

      const validReplies = c.replies.filter(r => r.file != null || r.reply_img);
      const repliesManifest = [];

      validReplies.forEach((r, rIdx) => {
        const rKey = `r_${cIdx}_${rIdx}`;
        if (r.file) {
          formData.append(rKey, r.file);
        }
        repliesManifest.push({
          key: rKey,
          reply_img: r.reply_img || "",
          text: r.text
        });
      });

      treeManifest.push({
        key: cKey,
        parent_crop_path: c.parent_crop_path || "",
        text: c.text,
        replies: repliesManifest
      });
    });

    formData.append("tree_manifest", JSON.stringify(treeManifest));

    // Tùy chọn video
    formData.append("voice_name", document.getElementById("voiceSelect").value);
    formData.append("voice_rate", document.getElementById("voiceRate").value);
    formData.append("bgm_choice", document.getElementById("bgmSelect").value);
    formData.append("bg_choice", document.getElementById("bgSelect").value);
    formData.append("bgm_volume_db", document.getElementById("bgmVolume").value);
    formData.append("mask_user", document.getElementById("maskUserToggle").checked ? "true" : "false");

    const customBgm = document.getElementById("customBgmInput").files[0];
    if (customBgm) formData.append("custom_bgm", customBgm);

    const customBg = document.getElementById("customBgInput").files[0];
    if (customBg) formData.append("custom_bg", customBg);

    // Hiển thị tiến trình
    progressBox.style.display = "block";
    resultBox.style.display = "none";
    progressPct.textContent = "0%";
    progressBarFill.style.width = "0%";
    progressStatus.textContent = "Đang gửi dữ liệu cây hội thoại...";
    progressSub.textContent = "AI đang chuẩn bị xử lý hình ảnh và giọng nói...";

    try {
      const res = await fetch("/api/render-tree", {
        method: "POST",
        body: formData
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || "Không thể khởi động render");
      }

      const data = await res.json();
      const jobId = data.job_id;

      // Bắt đầu Polling trạng thái tiến trình
      pollProgress(jobId);

    } catch (err) {
      alert("Lỗi: " + err.message);
      isRendering = false;
      btnSubmit.disabled = false;
      btnSubmit.classList.remove("btn-disabled-spam");
      btnSubmit.innerHTML = "<span>🚀</span><span>BẮT ĐẦU TẠO VIDEO TIKTOK NGAY (1 CLICK)</span>";
      progressBox.style.display = "none";
    }
  });
}

// ============================================================================
// 7. POLLING TIẾN TRÌNH RENDER & HỦY TIẾN TRÌNH (GLOBAL SCOPE)
// ============================================================================
let activePollJobId = null;
let pollTimer = null;

function setupCancelButton() {
  const btnCancel = document.getElementById("btnCancelProcess");
  if (!btnCancel) return;

  btnCancel.addEventListener("click", async () => {
    if (!activePollJobId) return;

    if (!confirm("Bạn có chắc chắn muốn hủy tiến trình đang chạy dở này không?")) {
      return;
    }

    btnCancel.disabled = true;
    btnCancel.innerHTML = "<span>⏳</span><span>ĐANG HỦY TIẾN TRÌNH...</span>";

    try {
      await fetch(`/api/cancel/${activePollJobId}`, { method: "POST" });
    } catch (err) {
      console.error("Lỗi gửi yêu cầu hủy:", err);
    }

    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }

    isRendering = false;
    activePollJobId = null;

    const btnSubmit = document.getElementById("btnSubmit");
    if (btnSubmit) {
      btnSubmit.disabled = false;
      btnSubmit.classList.remove("btn-disabled-spam");
      btnSubmit.innerHTML = "<span>🚀</span><span>AI TỰ ĐỘNG TẠO VIDEO TIKTOK (CHỈ CẦN THẢ ẢNH)</span>";
    }

    const btnReRender = document.getElementById("btnReRender");
    if (btnReRender) {
      btnReRender.disabled = false;
      btnReRender.innerHTML = "<span>⚡</span><span>TẠO LẠI VIDEO THEO CHỈNH SỬA (QUICK RE-RENDER)</span>";
    }

    const reRenderStatusMsg = document.getElementById("reRenderStatusMsg");
    if (reRenderStatusMsg) reRenderStatusMsg.style.display = "none";

    const progressBox = document.getElementById("progressBox");
    if (progressBox) progressBox.style.display = "none";

    btnCancel.disabled = false;
    btnCancel.innerHTML = "<span>🛑</span><span>HỦY TIẾN TRÌNH ĐANG CHẠY</span>";

    alert("🛑 Đã hủy tiến trình thành công! Bạn có thể chỉnh sửa lại kịch bản hoặc bắt đầu render mới.");
  });
}

function pollProgress(jobId) {
  activePollJobId = jobId;
  if (pollTimer) clearInterval(pollTimer);

  const progressBox = document.getElementById("progressBox");
  const progressPct = document.getElementById("progressPct");
  const progressBarFill = document.getElementById("progressBarFill");
  const progressStatus = document.getElementById("progressStatus");
  const progressSub = document.getElementById("progressSub");
  const resultBox = document.getElementById("resultBox");
  const finalVideoPlayer = document.getElementById("finalVideoPlayer");
  const btnDownloadVideo = document.getElementById("btnDownloadVideo");
  const btnSubmit = document.getElementById("btnSubmit");

  pollTimer = setInterval(async () => {
    try {
      const res = await fetch(`/api/status/${jobId}`);
      const status = await res.json();

      if (status.status === "cancelled") {
        clearInterval(pollTimer);
        pollTimer = null;
        isRendering = false;
        activePollJobId = null;
        if (progressBox) progressBox.style.display = "none";
        if (btnSubmit) {
          btnSubmit.disabled = false;
          btnSubmit.classList.remove("btn-disabled-spam");
          btnSubmit.innerHTML = "<span>🚀</span><span>AI TỰ ĐỘNG TẠO VIDEO TIKTOK (CHỈ CẦN THẢ ẢNH)</span>";
        }
        const btnReRender = document.getElementById("btnReRender");
        if (btnReRender) {
          btnReRender.disabled = false;
          btnReRender.innerHTML = "<span>⚡</span><span>TẠO LẠI VIDEO THEO CHỈNH SỬA (QUICK RE-RENDER)</span>";
        }
        return;
      }

      if (progressPct) progressPct.textContent = `${status.progress}%`;
      if (progressBarFill) progressBarFill.style.width = `${status.progress}%`;
      if (progressStatus) progressStatus.textContent = status.status_message || "Đang xử lý...";

      if (progressSub) {
        if (status.progress < 25) {
          progressSub.textContent = "🎨 Bo góc, đổ bóng & xóa ẩn danh tên người dùng...";
        } else if (status.progress < 50) {
          progressSub.textContent = "🎙️ Tạo giọng đọc đối đáp Nam/Nữ và chuông Ding...";
        } else if (status.progress < 85) {
          progressSub.textContent = "🎬 Render video chuẩn 1080x1920 (9:16) & hòa âm Lofi...";
        }
      }

      if (status.status === "completed") {
        clearInterval(pollTimer);
        pollTimer = null;
        activePollJobId = null;
        isRendering = false;
        if (btnSubmit) {
          btnSubmit.disabled = false;
          btnSubmit.classList.remove("btn-disabled-spam");
          btnSubmit.innerHTML = "<span>🚀</span><span>AI TỰ ĐỘNG TẠO VIDEO TIKTOK (CHỈ CẦN THẢ ẢNH)</span>";
        }
        
        const btnReRender = document.getElementById("btnReRender");
        if (btnReRender) {
          btnReRender.disabled = false;
          btnReRender.innerHTML = "<span>⚡</span><span>TẠO LẠI VIDEO THEO CHỈNH SỬA (QUICK RE-RENDER)</span>";
        }
        const statusMsg = document.getElementById("reRenderStatusMsg");
        if (statusMsg) statusMsg.style.display = "none";

        if (progressBox) progressBox.style.display = "none";
        if (resultBox) resultBox.style.display = "block";

        const videoUrl = status.video_url;
        if (finalVideoPlayer) {
          finalVideoPlayer.src = videoUrl;
          finalVideoPlayer.play();
        }
        if (btnDownloadVideo) {
          btnDownloadVideo.href = videoUrl;
        }

        // Render CapCut Storyboard Timeline Editor
        loadAndRenderCapCutEditor(jobId, status.storyboard);

        // Scroll xuống vùng kết quả
        if (resultBox) resultBox.scrollIntoView({ behavior: "smooth" });
      } else if (status.status === "failed") {
        clearInterval(pollTimer);
        pollTimer = null;
        activePollJobId = null;
        isRendering = false;
        if (btnSubmit) {
          btnSubmit.disabled = false;
          btnSubmit.classList.remove("btn-disabled-spam");
          btnSubmit.innerHTML = "<span>🚀</span><span>AI TỰ ĐỘNG TẠO VIDEO TIKTOK (CHỈ CẦN THẢ ẢNH)</span>";
        }
        const btnReRender = document.getElementById("btnReRender");
        if (btnReRender) {
          btnReRender.disabled = false;
          btnReRender.innerHTML = "<span>⚡</span><span>TẠO LẠI VIDEO THEO CHỈNH SỬA (QUICK RE-RENDER)</span>";
        }
        if (progressBox) progressBox.style.display = "none";
        alert("Lỗi quá trình tạo video: " + status.status_message);
      }
    } catch (err) {
      console.error("Lỗi poll status:", err);
    }
  }, 1200);
}

// ============================================================================
// 12. CAPCUT STORYBOARD TIMELINE & RE-RENDER ENGINE
// ============================================================================
let currentRenderJobId = null;

function calcAdaptiveSpeedText(text) {
  if (!text) return "1.50x (Cơ bản)";
  const words = text.trim().split(/\s+/).filter(w => w.length > 0).length;
  if (words <= 12) return `1.50x (${words} từ)`;
  if (words <= 25) return `1.62x (+8% - ${words} từ)`;
  if (words <= 45) return `1.74x (+16% - ${words} từ)`;
  if (words <= 70) return `1.88x (+25% - ${words} từ)`;
  return `2.00x (+33% Siêu tốc - ${words} từ)`;
}

async function loadAndRenderCapCutEditor(jobId, existingStoryboard = null) {
  currentRenderJobId = jobId;
  const editorBox = document.getElementById("capcutEditor");
  const scenesList = document.getElementById("capcutScenesList");
  if (!editorBox || !scenesList) return;

  editorBox.style.display = "block";
  scenesList.innerHTML = `<div style="text-align: center; color: var(--text-muted); padding: 25px;">⏳ Đang tải các khung hình phân cảnh...</div>`;

  let storyboard = existingStoryboard;
  if (!storyboard) {
    try {
      const res = await fetch(`/api/storyboard/${jobId}`);
      if (res.ok) {
        storyboard = await res.json();
      }
    } catch (e) {
      console.warn("Không thể tải storyboard:", e);
    }
  }

  if (!storyboard || !storyboard.segments || storyboard.segments.length === 0) {
    scenesList.innerHTML = `<div style="color: #ef4444; padding: 15px; text-align: center;">Chưa có dữ liệu phân cảnh cho video này.</div>`;
    return;
  }

  if (!allMemesCatalog || allMemesCatalog.length === 0) {
    await loadMemesCatalog();
  }

  scenesList.innerHTML = "";

  storyboard.segments.forEach((seg, idx) => {
    const card = document.createElement("div");
    card.className = "capcut-scene-card";
    card.setAttribute("data-seg-id", seg.segment_id);

    let tagHtml = "";
    if (seg.type === "topic") {
      tagHtml = `<span class="capcut-scene-tag tag-topic">📌 CHỦ ĐỀ CHÍNH</span>`;
    } else if (seg.type === "comment") {
      tagHtml = `<span class="capcut-scene-tag tag-comment">💬 BÌNH LUẬN #${seg.index || (idx)}</span>`;
    } else {
      tagHtml = `<span class="capcut-scene-tag tag-reply">↪️ PHẢN HỒI #${seg.parent_index}.${seg.reply_index}</span>`;
    }

    const timeText = (seg.start_s !== undefined && seg.end_s !== undefined)
      ? `${seg.start_s.toFixed(1)}s - ${seg.end_s.toFixed(1)}s`
      : "";

    let memeOptionsHtml = `<option value="none" ${(!seg.meme || seg.meme.id === "none") ? "selected" : ""}>❌ Tắt Meme (Không chèn)</option>`;
    allMemesCatalog.forEach(m => {
      if (m.id === "none") return;
      const isSel = (seg.meme && seg.meme.id === m.id) ? "selected" : "";
      memeOptionsHtml += `<option value="${escapeHtml(m.id)}" ${isSel}>${escapeHtml(m.name)}</option>`;
    });

    const currentMemeImg = (seg.meme && seg.meme.image_url) ? seg.meme.image_url : "";
    const hasMeme = Boolean(currentMemeImg);
    const currentMemeName = (seg.meme && seg.meme.name) ? seg.meme.name : (hasMeme ? "Meme đang chọn" : "Không dùng meme");

    card.innerHTML = `
      <div class="capcut-scene-header">
        <div class="capcut-scene-title">
          ${tagHtml}
          <span>${escapeHtml(seg.title || "Phân cảnh")}</span>
        </div>
        ${timeText ? `<span class="capcut-time-pill">⏱️ ${timeText}</span>` : ""}
      </div>
      
      <div class="capcut-scene-body">
        <!-- Cột 1: Khung hình xem trước thẻ bài -->
        <div class="capcut-thumb-col">
          <img src="${escapeHtml(seg.card_thumb)}" class="capcut-card-thumb" alt="Card" onerror="this.style.opacity='0.2'">
          <span class="capcut-thumb-label">Thẻ gốc đã cắt</span>
        </div>

        <!-- Cột 2: Lời đọc AI & Giọng -->
        <div class="capcut-text-col">
          <textarea class="capcut-text-editor" placeholder="Nhập lời đọc AI cho phân cảnh này...">${escapeHtml(seg.text)}</textarea>
          
          <div class="capcut-text-meta">
            <span class="capcut-speed-badge">⚡ Tốc độ AI: <strong>${calcAdaptiveSpeedText(seg.text)}</strong></span>
            
            <div class="capcut-voice-picker">
              <label style="font-size: 0.72rem; color: var(--text-dim);">Giọng:</label>
              <select class="capcut-voice-picker-select">
                <option value="vi-VN-HoaiMyNeural" ${(seg.voice && seg.voice.includes("HoaiMy")) ? "selected" : ""}>Hoài My (Nữ)</option>
                <option value="vi-VN-NamMinhNeural" ${(seg.voice && seg.voice.includes("NamMinh")) ? "selected" : ""}>Nam Minh (Nam)</option>
              </select>
              <button type="button" class="btn-preview-seg-voice" title="Nghe thử câu này">🔊 Nghe thử</button>
            </div>
          </div>
        </div>

        <!-- Cột 3: Tùy biến Meme với Mini Show trực quan -->
        <div class="capcut-meme-col" data-seg-id="${escapeHtml(seg.segment_id)}">
          <div class="capcut-meme-preview-box" data-seg-id="${escapeHtml(seg.segment_id)}" title="Bấm để mở Mini Show xem ảnh các meme">
            <img src="${currentMemeImg}" class="capcut-meme-img" style="${hasMeme ? '' : 'display:none;'}">
            <span class="capcut-meme-empty" style="${hasMeme ? 'display:none;' : ''}">❌ Không dùng meme</span>
          </div>
          <div class="capcut-cur-meme-title">${escapeHtml(currentMemeName)}</div>
          <button type="button" class="btn-open-minishow" data-seg-id="${escapeHtml(seg.segment_id)}">
            <span>🖼️</span> Mini Show (Xem ảnh)
          </button>
          <select class="capcut-meme-select" style="display: none;">
            ${memeOptionsHtml}
          </select>
        </div>
      </div>
    `;

    // Event 1: Gõ text cập nhật live số từ và tốc độ AI Adaptive Speed
    const textEditor = card.querySelector(".capcut-text-editor");
    const speedBadge = card.querySelector(".capcut-speed-badge strong");
    textEditor.addEventListener("input", () => {
      speedBadge.textContent = calcAdaptiveSpeedText(textEditor.value);
    });

    // Event 2: Đổi meme cập nhật thumbnail & label ngay lập tức
    const memeSelect = card.querySelector(".capcut-meme-select");
    const memeImg = card.querySelector(".capcut-meme-img");
    const memeEmpty = card.querySelector(".capcut-meme-empty");
    const memeTitleDisplay = card.querySelector(".capcut-cur-meme-title");
    memeSelect.addEventListener("change", () => {
      const selectedId = memeSelect.value;
      if (selectedId === "none") {
        memeImg.style.display = "none";
        memeEmpty.style.display = "block";
        if (memeTitleDisplay) memeTitleDisplay.textContent = "Không dùng meme";
      } else {
        const found = allMemesCatalog.find(m => m.id === selectedId);
        if (found) {
          if (found.image_url) {
            memeImg.src = found.image_url;
            memeImg.style.display = "block";
            memeEmpty.style.display = "none";
          }
          if (memeTitleDisplay) memeTitleDisplay.textContent = found.name;
        }
      }
    });

    // Mở Mini Show trực quan khi click nút hoặc preview box
    const openMiniShowHandler = () => {
      openMiniShowForScene(seg.segment_id, seg.title || `Phân cảnh #${idx + 1}`);
    };
    const btnMiniShow = card.querySelector(".btn-open-minishow");
    if (btnMiniShow) btnMiniShow.addEventListener("click", openMiniShowHandler);
    const previewBox = card.querySelector(".capcut-meme-preview-box");
    if (previewBox) previewBox.addEventListener("click", openMiniShowHandler);

    // Event 3: Nghe thử âm thanh đoạn này
    const btnPreview = card.querySelector(".btn-preview-seg-voice");
    btnPreview.addEventListener("click", async () => {
      const curText = textEditor.value.trim();
      const curVoice = card.querySelector(".capcut-voice-picker-select").value;
      const rateVal = document.getElementById("voiceRate") ? document.getElementById("voiceRate").value : "+50%";
      if (!curText) return;

      btnPreview.textContent = "⏳...";
      btnPreview.disabled = true;
      try {
        const pRes = await fetch("/api/preview-voice", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: curText, voice: curVoice, rate: rateVal })
        });
        const pData = await pRes.json();
        if (pData.audio_url) {
          const testAud = new Audio(pData.audio_url);
          testAud.play();
        }
      } catch (err) {
        console.error("Lỗi nghe thử:", err);
      } finally {
        btnPreview.textContent = "🔊 Nghe thử";
        btnPreview.disabled = false;
      }
    });

    scenesList.appendChild(card);
  });
}

function setupReRenderButton() {
  const btnReRender = document.getElementById("btnReRender");
  const statusMsg = document.getElementById("reRenderStatusMsg");
  if (!btnReRender) return;

  btnReRender.addEventListener("click", async () => {
    if (!currentRenderJobId) {
      alert("Chưa có video gốc để tạo lại!");
      return;
    }

    const segments = [];
    document.querySelectorAll(".capcut-scene-card").forEach(card => {
      const segId = card.getAttribute("data-seg-id");
      const text = card.querySelector(".capcut-text-editor").value.trim();
      const voice = card.querySelector(".capcut-voice-picker-select").value;
      const memeId = card.querySelector(".capcut-meme-select").value;
      segments.push({
        segment_id: segId,
        text: text,
        voice: voice,
        meme_id: memeId
      });
    });

    btnReRender.disabled = true;
    btnReRender.innerHTML = "<span>⏳</span><span>ĐANG TẠO LẠI VIDEO THEO CHỈNH SỬA...</span>";
    if (statusMsg) {
      statusMsg.style.display = "block";
      statusMsg.textContent = "⚡ AI đang đọc lại lời thoại mới & ghép meme bạn đã chọn...";
    }

    const progressBox = document.getElementById("progressBox");
    const progressPct = document.getElementById("progressPct");
    const progressBarFill = document.getElementById("progressBarFill");
    const progressStatus = document.getElementById("progressStatus");
    const progressSub = document.getElementById("progressSub");

    if (progressBox) {
      progressBox.style.display = "block";
      progressPct.textContent = "0%";
      progressBarFill.style.width = "0%";
      progressStatus.textContent = "Đang áp dụng chỉnh sửa CapCut...";
      progressSub.textContent = "Render lại giọng đọc và meme phân cảnh...";
      progressBox.scrollIntoView({ behavior: "smooth" });
    }

    try {
      const voiceRate = document.getElementById("voiceRate") ? document.getElementById("voiceRate").value : "+50%";
      const res = await fetch("/api/re-render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          job_id: currentRenderJobId,
          segments: segments,
          voice_rate: voiceRate
        })
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Không thể tạo lại video");
      }

      const data = await res.json();
      const newJobId = data.job_id;

      // Chạy pollProgress cho job mới
      pollProgress(newJobId);

    } catch (err) {
      alert("Lỗi tạo lại video: " + err.message);
      btnReRender.disabled = false;
      btnReRender.innerHTML = "<span>⚡</span><span>TẠO LẠI VIDEO THEO CHỈNH SỬA (QUICK RE-RENDER)</span>";
      if (statusMsg) statusMsg.style.display = "none";
      if (progressBox) progressBox.style.display = "none";
    }
  });
}

// ============================================================================
// 13. AI MEME INTELLIGENCE TRAINING UI
// ============================================================================
async function updateMemeTrainingStatus() {
  const statusText = document.getElementById("aiMemeStatusText");
  if (!statusText) return;
  try {
    const res = await fetch("/api/training-status");
    if (res.ok) {
      const data = await res.json();
      const validMemeCount = (allMemesCatalog && allMemesCatalog.length > 0)
        ? allMemesCatalog.filter(m => m.id !== 'none').length
        : 89;
      if (data.trained) {
        statusText.innerHTML = `AI Meme Intelligence: <strong>${data.total_examples} mẫu đào tạo</strong> • <strong>${data.total_classes} cảm xúc</strong> • <strong>${validMemeCount} Memes</strong>`;
      }
    }
  } catch (err) {
    console.warn("Lỗi đọc trạng thái training:", err);
  }
}

function setupMemeTrainingUI() {
  updateMemeTrainingStatus();

  const btnTrain = document.getElementById("btnTrainMemes");
  if (!btnTrain) return;

  btnTrain.addEventListener("click", async () => {
    const originalText = btnTrain.innerHTML;
    btnTrain.disabled = true;
    btnTrain.innerHTML = `<span>⏳</span> Đang huấn luyện...`;

    try {
      const res = await fetch("/api/train-memes", { method: "POST" });
      const data = await res.json();
      if (res.ok) {
        await updateMemeTrainingStatus();
        await loadMemesCatalog();
        alert("🎉 " + (data.message || "Đã huấn luyện thành công AI Meme Intelligence!"));
      } else {
        alert("Lỗi huấn luyện: " + (data.detail || "Không rõ nguyên nhân"));
      }
    } catch (err) {
      alert("Lỗi kết nối tới máy chủ khi huấn luyện: " + err.message);
    } finally {
      btnTrain.disabled = false;
      btnTrain.innerHTML = originalText;
    }
  });
}

// ============================================================================
// 14. MINI SHOW MEME PICKER (XEM ẢNH TRỰC QUAN THEO TÌNH HUỐNG)
// ============================================================================
let activeMiniShowSegId = null;
let activeMiniShowCategory = "all";
let miniShowSearchTerm = "";

function setupMiniShowUI() {
  const modal = document.getElementById("memeMiniShowModal");
  const btnClose = document.getElementById("btnCloseMiniShow");
  const searchInput = document.getElementById("miniShowSearchInput");
  const btnClearSearch = document.getElementById("btnClearMiniShowSearch");

  if (btnClose) {
    btnClose.addEventListener("click", closeMiniShow);
  }

  if (modal) {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeMiniShow();
    });
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modal && modal.style.display === "flex") {
      closeMiniShow();
    }
  });

  if (searchInput) {
    searchInput.addEventListener("input", (e) => {
      miniShowSearchTerm = e.target.value.trim().toLowerCase();
      if (btnClearSearch) {
        btnClearSearch.style.display = miniShowSearchTerm ? "block" : "none";
      }
      renderMiniShowGrid();
    });
  }

  if (btnClearSearch) {
    btnClearSearch.addEventListener("click", () => {
      if (searchInput) searchInput.value = "";
      miniShowSearchTerm = "";
      btnClearSearch.style.display = "none";
      renderMiniShowGrid();
      searchInput.focus();
    });
  }
}

function openMiniShowForScene(segId, segTitle) {
  activeMiniShowSegId = segId;
  const modal = document.getElementById("memeMiniShowModal");
  const label = document.getElementById("miniShowTargetSceneLabel");
  if (label) label.textContent = `Đang chọn cho: ${segTitle || 'Phân cảnh'}`;

  // Reset category & search
  activeMiniShowCategory = "all";
  miniShowSearchTerm = "";
  const searchInput = document.getElementById("miniShowSearchInput");
  if (searchInput) searchInput.value = "";
  const btnClearSearch = document.getElementById("btnClearMiniShowSearch");
  if (btnClearSearch) btnClearSearch.style.display = "none";

  renderMiniShowCategoryPills();
  renderMiniShowGrid();

  if (modal) modal.style.display = "flex";
}

function closeMiniShow() {
  const modal = document.getElementById("memeMiniShowModal");
  if (modal) modal.style.display = "none";
  activeMiniShowSegId = null;
}

function renderMiniShowCategoryPills() {
  const container = document.getElementById("miniShowCategoryPills");
  if (!container) return;
  container.innerHTML = "";

  const validCount = allMemesCatalog.filter(m => m.id !== 'none').length;
  const defaultCats = [
    { key: "all", label: `🌟 Tất cả (${validCount})` }
  ];
  const catsToRender = (allMemeCategories && allMemeCategories.length > 0) ? allMemeCategories : defaultCats;

  catsToRender.forEach(cat => {
    const pill = document.createElement("button");
    pill.type = "button";
    pill.className = `minishow-pill ${cat.key === activeMiniShowCategory ? 'active' : ''}`;
    pill.textContent = cat.label;
    pill.addEventListener("click", () => {
      activeMiniShowCategory = cat.key;
      document.querySelectorAll(".minishow-pill").forEach(p => p.classList.remove("active"));
      pill.classList.add("active");
      renderMiniShowGrid();
    });
    container.appendChild(pill);
  });
}

function renderMiniShowGrid() {
  const grid = document.getElementById("miniShowGrid");
  if (!grid) return;
  grid.innerHTML = "";

  // Tìm meme hiện đang chọn của phân cảnh active
  let currentSelectedMemeId = "none";
  if (activeMiniShowSegId) {
    const sceneCard = document.querySelector(`.capcut-scene-card[data-seg-id="${activeMiniShowSegId}"]`);
    if (sceneCard) {
      const sel = sceneCard.querySelector(".capcut-meme-select");
      if (sel) currentSelectedMemeId = sel.value;
    }
  }

  // 1. Luôn thêm lựa chọn: Tắt meme ở đầu
  const noneCard = document.createElement("div");
  noneCard.className = `minishow-card minishow-card-none ${currentSelectedMemeId === 'none' ? 'selected' : ''}`;
  noneCard.innerHTML = `
    <div style="font-size: 2.2rem; margin-bottom: 8px;">🚫</div>
    <div class="minishow-card-title" style="text-align: center; color: #f87171;">Tắt Meme (Không chèn)</div>
    <span class="minishow-card-badge" style="background: rgba(239,68,68,0.15); color: #fca5a5;">Không dùng hình ảnh</span>
  `;
  noneCard.addEventListener("click", () => {
    selectMemeForActiveScene("none");
  });
  grid.appendChild(noneCard);

  // 2. Lọc danh sách meme
  const filtered = allMemesCatalog.filter(m => {
    if (m.id === "none") return false;
    
    // Lọc theo tình huống / danh mục
    if (activeMiniShowCategory !== "all") {
      if (m.category_key !== activeMiniShowCategory) return false;
    }
    
    // Lọc theo từ khóa tìm kiếm
    if (miniShowSearchTerm) {
      const matchName = (m.name || "").toLowerCase().includes(miniShowSearchTerm);
      const matchCat = (m.category || "").toLowerCase().includes(miniShowSearchTerm);
      const matchId = (m.id || "").toLowerCase().includes(miniShowSearchTerm);
      if (!matchName && !matchCat && !matchId) return false;
    }
    return true;
  });

  if (filtered.length === 0) {
    const emptyMsg = document.createElement("div");
    emptyMsg.style.gridColumn = "1 / -1";
    emptyMsg.style.textAlign = "center";
    emptyMsg.style.padding = "35px";
    emptyMsg.style.color = "#94a3b8";
    emptyMsg.innerHTML = `🔍 Không tìm thấy meme nào phù hợp với từ khóa "${escapeHtml(miniShowSearchTerm)}". Vui lòng thử từ khóa khác!`;
    grid.appendChild(emptyMsg);
    return;
  }

  filtered.forEach(m => {
    const isSelected = (m.id === currentSelectedMemeId);
    const card = document.createElement("div");
    card.className = `minishow-card ${isSelected ? 'selected' : ''}`;
    card.innerHTML = `
      <div class="minishow-card-img-wrap">
        <img src="${escapeHtml(m.image_url)}" class="minishow-card-img" alt="${escapeHtml(m.name)}" loading="lazy">
      </div>
      <div class="minishow-card-title">${escapeHtml(m.name)}</div>
      <span class="minishow-card-badge">${escapeHtml(m.category || 'Meme')}</span>
    `;
    card.addEventListener("click", () => {
      selectMemeForActiveScene(m.id);
    });
    grid.appendChild(card);
  });
}

function selectMemeForActiveScene(memeId) {
  if (!activeMiniShowSegId) return;
  const sceneCard = document.querySelector(`.capcut-scene-card[data-seg-id="${activeMiniShowSegId}"]`);
  if (sceneCard) {
    const sel = sceneCard.querySelector(".capcut-meme-select");
    if (sel) {
      sel.value = memeId;
      sel.dispatchEvent(new Event("change"));
    }
  }
  closeMiniShow();
}

// ============================================================================
// 15. AI SITUATION DIRECTOR (TỰ ĐỘNG NHẬN DIỆN TÌNH HUỐNG & GỢI Ý NHẠC + NỀN)
// ============================================================================
let aiSituationTimer = null;
let lastAiSituationRec = null;

function triggerAiSituationAnalysis() {
  clearTimeout(aiSituationTimer);
  aiSituationTimer = setTimeout(async () => {
    // Thu thập toàn bộ nội dung text hiện có của bài (Topic + Comments)
    const topicText = state.topic.text || (document.getElementById("topicTextArea") ? document.getElementById("topicTextArea").value.trim() : "");
    const commentsList = [];
    state.comments.forEach(c => {
      if (c.text && c.text.trim()) commentsList.push(c.text.trim());
      (c.replies || []).forEach(r => {
        if (r.text && r.text.trim()) commentsList.push(r.text.trim());
      });
    });

    if (!topicText && commentsList.length === 0) {
      const banner = document.getElementById("aiSituationBanner");
      if (banner) banner.style.display = "none";
      return;
    }

    try {
      const res = await fetch("/api/analyze-situation", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic_text: topicText,
          comments: commentsList
        })
      });

      if (!res.ok) return;
      const data = await res.json();
      lastAiSituationRec = data;
      applyAiSituationRecommendation(data, false);
    } catch (err) {
      console.warn("Lỗi phân tích tình huống AI:", err);
    }
  }, 300);
}

function applyAiSituationRecommendation(data, isManual = false) {
  if (!data) return;
  const banner = document.getElementById("aiSituationBanner");
  const titleEl = document.getElementById("aiSituationTitle");
  const confEl = document.getElementById("aiSituationConfidence");
  const reasonEl = document.getElementById("aiSituationReason");
  const recBgmEl = document.getElementById("aiRecBgmName");
  const recBgEl = document.getElementById("aiRecBgName");

  if (banner) banner.style.display = "block";
  if (titleEl) titleEl.textContent = data.title;
  if (confEl) confEl.textContent = `Độ tin cậy: ${data.confidence_pct}`;
  if (reasonEl) {
    let kwText = "";
    if (data.detected_keywords && data.detected_keywords.length > 0) {
      kwText = `Từ khóa nhận diện: [${data.detected_keywords.join(", ")}] — `;
    }
    reasonEl.textContent = kwText + data.explanation;
  }
  if (recBgmEl) recBgmEl.textContent = data.recommended_bgm_name || data.recommended_bgm;
  if (recBgEl) recBgEl.textContent = data.recommended_bg_name || data.recommended_bg;

  // 1. Áp dụng Nhạc nền
  const bgmSelect = document.getElementById("bgmSelect");
  if (bgmSelect && data.recommended_bgm) {
    const hasOpt = Array.from(bgmSelect.options).some(o => o.value === data.recommended_bgm);
    if (hasOpt) {
      bgmSelect.value = data.recommended_bgm;
    }
  }

  // 2. Áp dụng Video nền
  const bgSelect = document.getElementById("bgSelect");
  if (bgSelect && data.recommended_bg) {
    const hasOpt = Array.from(bgSelect.options).some(o => o.value === data.recommended_bg);
    if (hasOpt) {
      bgSelect.value = data.recommended_bg;
    }
  }

  // 3. Áp dụng Âm lượng đề xuất
  const bgmVolume = document.getElementById("bgmVolume");
  const bgmVolumeLabel = document.getElementById("bgmVolumeLabel");
  if (bgmVolume && data.recommended_volume_db !== undefined) {
    bgmVolume.value = data.recommended_volume_db;
    if (bgmVolumeLabel) {
      let desc = "Êm dịu";
      if (data.recommended_volume_db > -18) desc = "Rõ nét";
      if (data.recommended_volume_db < -25) desc = "Thì thầm";
      bgmVolumeLabel.textContent = `${data.recommended_volume_db} dB (${desc})`;
    }
  }

  // 4. Kích hoạt Category Pill tương ứng
  if (data.category_id && presets && presets.categories) {
    const targetIdx = presets.categories.findIndex(c => c.id === data.category_id);
    if (targetIdx !== -1) {
      document.querySelectorAll(".category-pill").forEach((pill, idx) => {
        if (idx === targetIdx) {
          pill.classList.add("active");
        } else {
          pill.classList.remove("active");
        }
      });
    }
  }

  if (isManual) {
    const btnReapply = document.getElementById("btnReapplyAiRec");
    if (btnReapply) {
      const orig = btnReapply.textContent;
      btnReapply.textContent = "✅ Đã áp dụng!";
      setTimeout(() => { btnReapply.textContent = orig; }, 1500);
    }
  }
}
