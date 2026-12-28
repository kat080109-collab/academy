const TZ = 'Europe/Moscow';

const TASKS = {
  28: ['Интересно, что ты сейчас…', 'расскажи, чем сейчас наполнена твоя жизнь. о чём думаешь, что тебя радует или волнует? представь, что будущий ты ничего не знает о сегодняшнем тебе.'],
  29: ['У меня к тебе большие планы', 'чего ты хочешь от 2027 года? что мечтаешь попробовать, увидеть, изменить или наконец сделать? можно даже то, что сейчас кажется совершенно нереальным.'],
  30: ['Надеюсь, ты не забыл…', 'что из сегодняшней жизни тебе особенно хочется сохранить? человека, привычку, интерес, принцип или какое-то чувство?'],
  31: ['Ну что, как ты там?', 'оставь несколько слов себе — просто расскажи, что чувствуешь сегодня, чего ждёшь от нового года и что хочешь пожелать себе.']
};

const INTRO = 'привет, дорогой друг!\n\nв этом боте тебя ждут четыре небольших задания — по одному на каждый из последних дней декабря. отвечай на вопросы в своём темпе: это маленькая пауза, чтобы подумать о себе и о том, чего хочется от нового года.\n\nникаких оценок и правильных ответов. просто несколько минут для себя.\n\nкогда будешь готов, нажми «задание дня».';
const OUTRO = 'вот и подошёл к концу наш новогодний адвент!\n\nспасибо, что провёл эти четыре дня с нами и нашёл время для себя. пусть в новом году будет больше поводов гордиться собой, смелых мечтаний и счастливых моментов.\n\nс наступающим новым годом, Первый!';

function doGet() {
  return HtmlService.createHtmlOutput('advent bot is running');
}

function doPost(e) {
  try {
    const props = PropertiesService.getScriptProperties();
    const key = props.getProperty('WEBHOOK_KEY');
    if (!key || !e || !e.parameter || e.parameter.key !== key) {
      return HtmlService.createHtmlOutput('ok');
    }
    const update = JSON.parse(e.postData.contents);
    if (update.callback_query) {
      const cq = update.callback_query;
      telegram('answerCallbackQuery', { callback_query_id: cq.id });
      if (cq.data === 'today') sendTask(cq.message.chat.id);
    } else if (update.message && update.message.text) {
      handleMessage(update.message);
    }
  } catch (err) {
    console.error(err);
  }
  return HtmlService.createHtmlOutput('ok');
}

function handleMessage(message) {
  const chatId = message.chat.id;
  const text = message.text.trim();
  if (text.startsWith('/start')) {
    sendMessage(chatId, INTRO, { inline_keyboard: [[{ text: 'задание дня', callback_data: 'today' }]] });
    return;
  }
  if (text === '/today' || text === '/задание') {
    sendTask(chatId);
    return;
  }
  if (text.startsWith('/')) {
    sendMessage(chatId, 'нажми /today, чтобы получить задание дня.');
    return;
  }
  const day = Number(Utilities.formatDate(new Date(), TZ, 'd'));
  if (day === 31) {
    sendMessage(chatId, 'спасибо за ответ! ✨');
    sendMessage(chatId, OUTRO);
  } else if (day >= 28 && day <= 30) {
    sendMessage(chatId, 'ответ принят! спасибо, что уделил время себе. возвращайся завтра за следующим вопросом.');
  } else {
    sendMessage(chatId, 'спасибо за сообщение! чтобы получить вопрос адвента, нажми /today.');
  }
}

function sendTask(chatId) {
  const month = Number(Utilities.formatDate(new Date(), TZ, 'M'));
  const day = Number(Utilities.formatDate(new Date(), TZ, 'd'));
  if (month !== 12 || day < 28 || day > 31) {
    sendMessage(chatId, 'адвент проходит с 28 по 31 декабря. возвращайся в эти дни!');
    return;
  }
  const task = TASKS[day];
  const text = 'день ' + (day - 27) + ' из 4\n\n' + task[0] + '\n\n' + task[1] + '\n\nнапиши свой ответ следующим сообщением. бот не сохраняет ответы — они останутся только в твоём чате.';
  sendMessage(chatId, text);
}

function sendMessage(chatId, text, markup) {
  const data = { chat_id: chatId, text: text };
  if (markup) data.reply_markup = markup;
  telegram('sendMessage', data);
}

function telegram(method, data) {
  const token = PropertiesService.getScriptProperties().getProperty('BOT_TOKEN');
  if (!token) throw new Error('BOT_TOKEN is not set in Script Properties');
  const response = UrlFetchApp.fetch('https://api.telegram.org/bot' + token + '/' + method, {
    method: 'post',
    contentType: 'application/json',
    payload: JSON.stringify(data),
    muteHttpExceptions: true
  });
  const result = JSON.parse(response.getContentText());
  if (!result.ok) throw new Error(response.getContentText());
  return result;
}

function setupWebhook() {
  const props = PropertiesService.getScriptProperties();
  const token = props.getProperty('BOT_TOKEN');
  const key = props.getProperty('WEBHOOK_KEY');
  const url = ScriptApp.getService().getUrl();
  if (!token || !key || !url) throw new Error('Set BOT_TOKEN and WEBHOOK_KEY in Script Properties, then deploy as a Web App first.');
  const result = UrlFetchApp.fetch('https://api.telegram.org/bot' + token + '/setWebhook', {
    method: 'post',
    payload: { url: url + '?key=' + encodeURIComponent(key), drop_pending_updates: 'true' },
    muteHttpExceptions: true
  });
  Logger.log(result.getContentText());
}
