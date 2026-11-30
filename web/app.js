const API = '';

const state = {
  voices: [],
  presets: [],
  selectedVoice: null,
  selectedPreset: null,
  audioUrl: null,
};

const elements = {
  voices: document.getElementById('voice-options'),
  context: document.getElementById('context'),
  preset: document.getElementById('preset'),
  message: document.getElementById('message'),
  count: document.getElementById('char-count'),
  variables: document.getElementById('variable-fields'),
  generate: document.getElementById('generate'),
  feedback: document.getElementById('feedback'),
  placeholder: document.getElementById('audio-placeholder'),
  result: document.getElementById('audio-result'),
  player: document.getElementById('audio-player'),
  download: document.getElementById('download-audio'),
};

function setFeedback(message = '', type = '') {
  elements.feedback.textContent = message;
  elements.feedback.className = `feedback ${type}`;
}

function updateGenerateButton() {
  elements.generate.disabled = !state.selectedVoice ||
    !elements.message.value.trim();
}

function updateCount() {
  elements.count.textContent = elements.message.value.length;
  updateGenerateButton();
}

async function loadVoices() {
  const response = await fetch(`${API}/api/voices`);
  if (!response.ok) throw new Error('Não foi possível carregar as vozes.');

  const data = await response.json();
  state.voices = data.voices;

  elements.voices.innerHTML = '';

  state.voices.forEach((voice) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'voice-option';
    button.innerHTML = `
      <strong>${voice.name}</strong>
      <small>${voice.persona}</small>
    `;

    button.addEventListener('click', () => {
      state.selectedVoice = voice.voice_id;

      document.querySelectorAll('.voice-option').forEach((item) => {
        item.classList.remove('selected');
      });

      button.classList.add('selected');
      updateGenerateButton();
      setFeedback(`Voz selecionada: ${voice.name}`);
    });

    elements.voices.appendChild(button);
  });

  if (state.voices.length) {
    elements.voices.querySelector('button').click();
  }
}

async function loadPresets() {
  const response = await fetch(`${API}/api/presets`);
  if (!response.ok) throw new Error('Não foi possível carregar os presets.');

  const data = await response.json();
  state.presets = data.presets;

  const contexts = [...new Map(
    state.presets.map((preset) => [
      preset.context,
      preset.context_label,
    ])
  )];

  contexts.forEach(([value, label]) => {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = label;
    elements.context.appendChild(option);
  });
}

function loadContextPresets() {
  const context = elements.context.value;

  elements.preset.innerHTML =
    '<option value="">Selecione uma mensagem</option>';

  elements.preset.disabled = !context;
  state.selectedPreset = null;
  elements.variables.innerHTML = '';

  if (!context) return;

  const filtered = state.presets.filter(
    (preset) => preset.context === context
  );

  filtered.forEach((preset) => {
    const option = document.createElement('option');
    option.value = preset.id;
    option.textContent = `${preset.id} · ${preset.situation} — ${preset.persona}`;
    elements.preset.appendChild(option);
  });
}

function loadSelectedPreset() {
  const presetId = elements.preset.value;

  state.selectedPreset = state.presets.find(
    (preset) => preset.id === presetId
  ) || null;

  elements.variables.innerHTML = '';

  if (!state.selectedPreset) return;

  elements.message.value = state.selectedPreset.text;

  state.selectedPreset.variables.forEach((variable) => {
    const wrapper = document.createElement('div');
    wrapper.className = 'field';

    const label = document.createElement('label');
    label.textContent = variable.name.replaceAll('_', ' ');
    label.htmlFor = `variable-${variable.name}`;

    if (variable.required) {
      label.textContent += ' *';
    }

    const input = document.createElement('input');
    input.type = 'text';
    input.id = `variable-${variable.name}`;
    input.dataset.variable = variable.name;
    input.placeholder = 'Informe o ponto de referência';
    input.required = variable.required;

    input.style.width = '100%';
    input.style.height = '46px';
    input.style.padding = '0 13px';
    input.style.border = '1px solid #e8e3d9';
    input.style.borderRadius = '11px';

    wrapper.append(label, input);
    elements.variables.appendChild(wrapper);
  });

  updateCount();
}

function collectVariables() {
  const variables = {};

  elements.variables
    .querySelectorAll('[data-variable]')
    .forEach((input) => {
      variables[input.dataset.variable] = input.value.trim();
    });

  return variables;
}

function showAudio(blob) {
  if (state.audioUrl) {
    URL.revokeObjectURL(state.audioUrl);
  }

  state.audioUrl = URL.createObjectURL(blob);

  elements.player.src = state.audioUrl;
  elements.download.href = state.audioUrl;

  elements.placeholder.hidden = true;
  elements.result.hidden = false;
}

async function generateAudio() {
  const voiceId = state.selectedVoice;
  const text = elements.message.value.trim();

  if (!voiceId || !text) {
    setFeedback('Selecione uma voz e informe uma mensagem.', 'error');
    return;
  }

  const usePreset = Boolean(state.selectedPreset);
  const variables = collectVariables();

  if (usePreset) {
    const missing = state.selectedPreset.variables.find(
      (variable) =>
        variable.required && !variables[variable.name]
    );

    if (missing) {
      setFeedback(
        `Preencha o campo ${missing.name.replaceAll('_', ' ')}.`,
        'error'
      );
      return;
    }
  }

  const endpoint = usePreset
    ? '/api/generate-preset'
    : '/api/generate';

  const payload = usePreset
    ? {
        voice_id: voiceId,
        preset_id: state.selectedPreset.id,
        variables,
      }
    : {
        voice_id: voiceId,
        text,
      };

  elements.generate.disabled = true;
  elements.generate.innerHTML = '<span>Gerando áudio...</span><span>◌</span>';
  setFeedback('Aguarde. A geração pode levar alguns instantes.');

  try {
    const response = await fetch(`${API}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      let message = 'Não foi possível gerar o áudio.';

      try {
        const error = await response.json();
        message = error.detail || message;
      } catch (_) {}

      throw new Error(message);
    }

    const blob = await response.blob();
    showAudio(blob);
    setFeedback('Áudio gerado com sucesso!', 'success');
  } catch (error) {
    setFeedback(error.message, 'error');
  } finally {
    elements.generate.innerHTML = '<span>Gerar áudio</span><span aria-hidden="true">↗</span>';
    updateGenerateButton();
  }
}

elements.context.addEventListener('change', loadContextPresets);
elements.preset.addEventListener('change', loadSelectedPreset);
elements.message.addEventListener('input', updateCount);
elements.generate.addEventListener('click', generateAudio);

async function initialize() {
  try {
    await Promise.all([loadVoices(), loadPresets()]);
  } catch (error) {
    setFeedback(error.message, 'error');
  }
}

initialize();
