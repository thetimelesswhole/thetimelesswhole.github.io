// Chỉ tải khi thiết bị không tự đọc được tiếng Việt. Bộ tổng hợp eSpeak NG
// chạy riêng trên thiết bị. Xem espeak-ng/SOURCE.txt và espeak-ng/COPYING.txt.
export function docDuPhong(am, layCau, batDau, hetCau, loi) {
  const may = new Worker('espeak-ng/espeakng.worker.js');
  let hetGio, daDong = false;
  let mau = [];

  function doi() {
    clearTimeout(hetGio);
    hetGio = setTimeout(loi, 30000);
  }

  function yeuCau() {
    const text = layCau();
    if (!text || daDong) return;
    doi();
    may.postMessage({method: 'synthesize', args: [text], callback: 'doc'});
  }

  function phat() {
    clearTimeout(hetGio);
    const soMau = mau.reduce((n, a) => n + a.length, 0);
    if (!soMau) return loi();
    // Bản eSpeak NG này xuất mỗi mẫu 22.050 Hz hai lần liên tiếp.
    const dem = am.createBuffer(1, soMau, 44100);
    const kenh = dem.getChannelData(0);
    let offset = 0;
    for (const doan of mau) {
      kenh.set(doan, offset);
      offset += doan.length;
    }
    mau = [];
    const nguon = am.createBufferSource();
    nguon.buffer = dem;
    nguon.connect(am.destination);
    nguon.onended = () => {
      if (daDong) return;
      hetCau();
      yeuCau();
    };
    nguon.start();
    batDau();
  }

  may.onerror = loi;
  may.onmessage = ({data}) => {
    if (daDong) return;
    try {
      if (data === 'ready') {
        may.postMessage({method: 'set_voice', args: ['vi'], callback: 'vi'});
      } else if (data.callback === 'vi') {
        if (data.result[0] !== 0) return loi();
        may.postMessage({method: 'set_rate', args: [138]});
        yeuCau();
      } else if (data.callback === 'doc') {
        if (data.done) phat();
        else mau.push(new Float32Array(data.result[0]));
      }
    } catch { loi(); }
  };

  doi();
  return () => {
    daDong = true;
    clearTimeout(hetGio);
    may.terminate();
  };
}
