// static/js/main.js
// គ្រប់គ្រងការបើក Paywall Modal ការជ្រើសកញ្ចប់ និងការបញ្ជូនទម្រង់ទៅ Flask API

document.addEventListener('DOMContentLoaded', () => {
  const modalEl = document.getElementById('paymentModal');
  if (!modalEl) return;

  // បង្កើត Instance របស់ Bootstrap Modal
  if (typeof bootstrap === 'undefined') return;
  const paymentModal = new bootstrap.Modal(modalEl);

  // ធាតុ DOM សំខាន់ៗ
  const lockTriggers = document.querySelectorAll('.lock-item, .lock-btn, [data-lock="true"]');
  const packageCards = document.querySelectorAll('.package-card');
  const packageSelect = document.getElementById('packageSelect');
  const paymentAmount = document.getElementById('paymentAmount');
  const bankAccountName = document.getElementById('bankAccountName');
  const paymentOrderForm = document.getElementById('paymentOrderForm');
  const btnSubmitOrder = document.getElementById('btnSubmitOrder');
  const btnText = btnSubmitOrder.querySelector('.btn-text');
  const btnSpinner = btnSubmitOrder.querySelector('.spinner-border');
  const errorAlert = document.getElementById('paymentErrorAlert');

  // ធាតុសម្រាប់ប្តូរជំហានក្នុង Modal
  const stepForm = document.getElementById('paymentStepForm');
  const stepSuccess = document.getElementById('paymentStepSuccess');
  const displayOrderId = document.getElementById('displayOrderId');
  const telegramQrContainer = document.getElementById('telegramQrContainer');
  const telegramLinkBtn = document.getElementById('telegramLinkBtn');
  const telegramLinkInput = document.getElementById('telegramLinkInput');
  const btnCopyTelegramLink = document.getElementById('btnCopyTelegramLink');
  const btnBackToForm = document.getElementById('btnBackToForm');

  // តម្លៃកញ្ចប់ (ត្រូវគ្នាជាមួយ Backend)
  const PACKAGE_PRICES = {
    starter: '0.24',
    standard: '0.49',
    pro: '0.99'
  };

  // អនុគមន៍បង្ហាញសារកំហុស
  function showError(message) {
    errorAlert.textContent = message;
    errorAlert.classList.remove('d-none');
  }

  // អនុគមន៍លាក់សារកំហុស
  function clearError() {
    errorAlert.textContent = '';
    errorAlert.classList.add('d-none');
  }

  // អនុគមន៍កំណត់ស្ថានភាពកំពុងដំណើរការលើប៊ូតុង "បន្ត"
  function setLoading(isLoading) {
    btnSubmitOrder.disabled = isLoading;
    if (isLoading) {
      btnText.textContent = 'កំពុងដំណើរការ...';
      btnSpinner.classList.remove('d-none');
    } else {
      btnText.textContent = 'បន្ត';
      btnSpinner.classList.add('d-none');
    }
  }

  // អនុគមន៍ធ្វើសមកាលកម្មកញ្ចប់រវាង Card, Select និងចំនួនលុយ
  function selectPackage(pkgKey) {
    const price = PACKAGE_PRICES[pkgKey];
    if (!price) return;

    packageCards.forEach((card) => {
      card.classList.toggle('active', card.dataset.package === pkgKey);
    });

    packageSelect.value = pkgKey;
    paymentAmount.value = price;
  }

  // អនុគមន៍កំណត់ Modal ត្រឡប់ទៅជំហានទី ១ វិញ
  function resetModalToForm() {
    clearError();
    stepSuccess.classList.add('d-none');
    stepForm.classList.remove('d-none');
    telegramQrContainer.innerHTML = '';
  }

  // ១. ចុចលើធាតុ Lock ដើម្បីបើក Paywall Modal
  lockTriggers.forEach((el) => {
    el.addEventListener('click', (event) => {
      event.preventDefault();
      resetModalToForm();
      paymentModal.show();
    });
  });

  // ២. ជ្រើសកញ្ចប់តាមរយៈ Card (គាំទ្រទាំង Click និង Keyboard)
  packageCards.forEach((card) => {
    card.addEventListener('click', () => {
      selectPackage(card.dataset.package);
    });
    card.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        selectPackage(card.dataset.package);
      }
    });
  });

  // ៣. ជ្រើសកញ្ចប់តាមរយៈ Dropdown Select
  packageSelect.addEventListener('change', () => {
    selectPackage(packageSelect.value);
  });

  // ៤. បង្ហាញ QR Code នៃ Telegram Link (ប្រើ qr_code_base64 ពី Server ឬ QRCode.js)
  function renderTelegramQR(telegramLink, qrCodeBase64) {
    telegramQrContainer.innerHTML = '';

    // ប្រសិនបើ Backend បានត្រឡប់រូបភាព QR Base64 មកផ្ទាល់
    if (qrCodeBase64) {
      const img = document.createElement('img');
      img.src = qrCodeBase64;
      img.alt = 'QR Code សម្រាប់បើក Telegram';
      img.style.width = '180px';
      img.style.height = '180px';
      telegramQrContainer.appendChild(img);
      return;
    }

    // ប្រសិនបើមាន Library QRCode.js នៅលើ Frontend
    if (typeof QRCode !== 'undefined') {
      new QRCode(telegramQrContainer, {
        text: telegramLink,
        width: 180,
        height: 180,
        colorDark: '#1E40AF',
        colorLight: '#FFFFFF',
        correctLevel: QRCode.CorrectLevel.H
      });
      return;
    }

    // ករណីគ្មាន Library បង្ហាញសារជំនួស
    telegramQrContainer.innerHTML =
      '<p class="small text-muted mb-0 px-2">សូមចុចប៊ូតុងខាងក្រោម ដើម្បីបើក Telegram</p>';
  }

  // ៥. បញ្ជូនទម្រង់ទៅ API /api/create-order
  paymentOrderForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    clearError();

    const accountName = bankAccountName.value.trim();
    const selectedPkg = packageSelect.value;
    const amount = parseFloat(paymentAmount.value);

    // ផ្ទៀងផ្ទាត់ទិន្នន័យមុនបញ្ជូន
    if (!accountName) {
      showError('សូមបញ្ចូលឈ្មោះគណនីធនាគាររបស់អ្នក។');
      bankAccountName.focus();
      return;
    }

    if (!PACKAGE_PRICES[selectedPkg]) {
      showError('សូមជ្រើសរើសកញ្ចប់ឱ្យបានត្រឹមត្រូវ។');
      return;
    }

    setLoading(true);

    try {
      const response = await fetch('/api/create-order', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': document.querySelector('meta[name="csrf-token"]')?.content || ''
        },
        body: JSON.stringify({
          bank_account_name: accountName,
          package: selectedPkg,
          amount: amount
        })
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        showError(data.error || 'មិនអាចបង្កើតការបញ្ជាទិញបានទេ។ សូមព្យាយាមម្តងទៀត។');
        return;
      }

      // បង្ហាញលេខកូដបញ្ជាទិញ Telegram Link និង QR Code
      displayOrderId.textContent = data.order_id;
      telegramLinkBtn.href = data.telegram_link;
      telegramLinkInput.value = data.telegram_link;
      renderTelegramQR(data.telegram_link, data.qr_code_base64 || null);

      // ប្តូរទៅជំហានទី ២
      stepForm.classList.add('d-none');
      stepSuccess.classList.remove('d-none');
    } catch (error) {
      console.error('កំហុសពេលហៅ /api/create-order:', error);
      showError('មានបញ្ហាក្នុងការតភ្ជាប់ទៅម៉ាស៊ីនមេ។ សូមពិនិត្យអ៊ីនធឺណិតរបស់អ្នក។');
    } finally {
      setLoading(false);
    }
  });

  // ៦. ចម្លងតំណភ្ជាប់ Telegram
  btnCopyTelegramLink.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(telegramLinkInput.value);
      const originalText = btnCopyTelegramLink.textContent;
      btnCopyTelegramLink.textContent = 'បានចម្លង!';
      setTimeout(() => {
        btnCopyTelegramLink.textContent = originalText;
      }, 2000);
    } catch {
      telegramLinkInput.select();
      document.execCommand('copy');
    }
  });

  // ៧. ត្រឡប់ទៅកែប្រែទម្រង់វិញ
  btnBackToForm.addEventListener('click', () => {
    resetModalToForm();
  });

  // កំណត់ឡើងវិញពេលបិទ Modal
  modalEl.addEventListener('hidden.bs.modal', () => {
    resetModalToForm();
  });
});