const API = '';

const state = {
  voices: [],
  presets: [],
  selectedVoice: null,
  selectedPreset: null,
  audioUrl: null,
  confirmedLocation: null,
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

  state.confirmedLocation = null;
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
    input.placeholder = state.selectedPreset.id === '02'
      ? 'Selecione uma referência encontrada'
      : 'Informe o ponto de referência';
    input.required = variable.required;

    if (state.selectedPreset.id === '02' && variable.name === 'PONTO_REFERENCIA') {
      input.readOnly = true;
    }

    input.style.width = '100%';
    input.style.height = '46px';
    input.style.padding = '0 13px';
    input.style.border = '1px solid #e8e3d9';
    input.style.borderRadius = '11px';

    wrapper.append(label, input);
    elements.variables.appendChild(wrapper);
  });

  if (state.selectedPreset.id === '02') {
    addLocationSearch();
  }

  updateCount();
}

function addLocationSearch() {
  const wrapper = document.createElement('div');
  wrapper.className = 'field location-search';

  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = 'Usar minha localização';

  const results = document.createElement('div');
  results.className = 'location-results';
  results.setAttribute('aria-live', 'polite');

  function confirmCandidate(candidate) {
    const field = elements.variables.querySelector(
      '[data-variable="PONTO_REFERENCIA"]'
    );

    if (!field) return;

    field.value = candidate.name;
    state.confirmedLocation = candidate;

    results.replaceChildren();

    const confirmation = document.createElement('p');
    confirmation.textContent =
      `Referência confirmada: ${candidate.name}`;

    results.appendChild(confirmation);
    setFeedback('Ponto de referência confirmado.');
  }

  function showAlternatives(candidates) {
    results.replaceChildren();

    const instruction = document.createElement('p');
    instruction.textContent = 'Escolha outra referência próxima:';
    results.appendChild(instruction);

    candidates.forEach((candidate) => {
      const option = document.createElement('button');
      option.type = 'button';
      option.textContent =
        `${candidate.name} · ${candidate.distance} m`;

      option.addEventListener('click', () => {
        confirmCandidate(candidate);
      });

      results.appendChild(option);
    });
  }

  button.addEventListener('click', () => {
    if (!navigator.geolocation) {
      results.textContent =
        'Seu navegador não oferece suporte à localização.';
      return;
    }

    button.disabled = true;
    state.confirmedLocation = null;

    const field = elements.variables.querySelector(
      '[data-variable="PONTO_REFERENCIA"]'
    );
    if (field) field.value = '';

    results.textContent =
      'Aguardando sua autorização e buscando referências próximas...';

    navigator.geolocation.getCurrentPosition(async (position) => {
      try {
        const response = await fetch(`${API}/api/location-context`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
          }),
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            data.detail ||
            'Não foi possível identificar referências próximas.'
          );
        }

        const candidates = data.candidates || [];

        if (!candidates.length) {
          results.textContent =
            'Não encontramos referências próximas. Você pode tentar novamente.';
          return;
        }

        const suggestedName = data.context?.reference_point;

        const suggested = candidates.find(
          (candidate) => candidate.name === suggestedName
        ) || candidates[0];

        results.replaceChildren();

        const title = document.createElement('p');
        title.textContent = 'Encontramos uma possível referência:';

        const suggestion = document.createElement('p');
        suggestion.textContent =
          `${suggested.name} · aproximadamente ${suggested.distance} m`;

        const confirmButton = document.createElement('button');
        confirmButton.type = 'button';
        confirmButton.textContent = 'Confirmar referência';
        confirmButton.addEventListener('click', () => {
          confirmCandidate(suggested);
        });

        const alternativesButton = document.createElement('button');
        alternativesButton.type = 'button';
        alternativesButton.textContent = 'Escolher outro ponto';
        alternativesButton.addEventListener('click', () => {
          showAlternatives(candidates);
        });

        results.append(
          title,
          suggestion,
          confirmButton,
          alternativesButton
        );

      } catch (error) {
        results.textContent = error.message;
      } finally {
        button.disabled = false;
      }
    }, (error) => {
      const messages = {
        1: 'A localização não foi autorizada. Permita o acesso e tente novamente.',
        2: 'Não foi possível obter sua localização. Tente novamente.',
        3: 'A solicitação expirou. Tente novamente.',
      };

      results.textContent = messages[error.code] ||
        'Não foi possível acessar sua localização.';

      button.disabled = false;
    }, {
      enableHighAccuracy: false,
      timeout: 15000,
      maximumAge: 0,
    });
  });

  wrapper.append(button, results);
  elements.variables.appendChild(wrapper);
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

  if (usePreset && state.selectedPreset.id === '02') {
    const field = elements.variables.querySelector(
      '[data-variable="PONTO_REFERENCIA"]'
    );

    if (
      !state.confirmedLocation ||
      !field ||
      field.value !== state.confirmedLocation.name
    ) {
      setFeedback(
        'Busque e confirme um ponto de referência antes de gerar o áudio.',
        'error'
      );
      return;
    }
  }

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
