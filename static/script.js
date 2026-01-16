// Legacy script.js - Enhanced version available in enhanced.js
// This file is kept for backward compatibility

const video = document.getElementById('video');
const captureBtn = document.getElementById('capture');
const result = document.getElementById('result');

// Check if enhanced.js is loaded
if (typeof Utils !== 'undefined') {
  console.log('Enhanced UI system detected. Using enhanced functionality.');
  // Enhanced functionality is handled by enhanced.js
} else {
  console.log('Using legacy camera functionality.');
  
  // Legacy webcam access
  navigator.mediaDevices.getUserMedia({ video: true })
    .then(stream => {
      video.srcObject = stream;
    })
    .catch(err => {
      if (result) {
        result.innerText = "Camera access denied.";
      }
      console.error("Camera error:", err);
    });

  // Legacy capture and send function
  function captureAndSend() {
    if (!video.videoWidth || !video.videoHeight) {
      console.log('Video not ready yet');
      return;
    }

    let canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    let ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0);

    canvas.toBlob(blob => {
      let formData = new FormData();
      formData.append("image", blob, "capture.jpg");

      fetch("/recognize", { method: "POST", body: formData })
        .then(res => res.json())
        .then(data => {
          console.log("Server response:", data);

          if (data.status === "found") {
            if (result) {
              result.innerText = `Hello ${data.name} (${data.relation})`;
            }
          } else if (data.status === "not_found") {
            if (result) {
              result.innerText = "Face not recognized. Redirecting...";
            }
            setTimeout(() => {
              window.location.href = data.redirect_url;
            }, 1000);
          } else {
            if (result) {
              result.innerText = "Unexpected response.";
            }
            console.error("Unexpected response format:", data);
          }
        })
        .catch(err => {
          console.error("Recognition error:", err);
          if (result) {
            result.innerText = "Error recognizing face.";
          }
        });
    }, "image/jpeg");
  }

  // Legacy event listeners
  if (captureBtn) {
    captureBtn.addEventListener("click", captureAndSend);
  }
  
  document.addEventListener("keydown", e => {
    if (e.key === "c") captureAndSend();
  });
}
