const EN_ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen']
const EN_TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']
const HI_ONES = ['शून्य', 'एक', 'दो', 'तीन', 'चार', 'पाँच', 'छह', 'सात', 'आठ', 'नौ', 'दस', 'ग्यारह', 'बारह', 'तेरह', 'चौदह', 'पंद्रह', 'सोलह', 'सत्रह', 'अठारह', 'उन्नीस']
const HI_TENS = ['', '', 'बीस', 'तीस', 'चालीस', 'पचास', 'साठ', 'सत्तर', 'अस्सी', 'नब्बे']
const HI_20_TO_99 = [
  'बीस', 'इक्कीस', 'बाईस', 'तेईस', 'चौबीस', 'पच्चीस', 'छब्बीस', 'सत्ताईस', 'अट्ठाईस', 'उनतीस',
  'तीस', 'इकतीस', 'बत्तीस', 'तैंतीस', 'चौंतीस', 'पैंतीस', 'छत्तीस', 'सैंतीस', 'अड़तीस', 'उनतालीस',
  'चालीस', 'इकतालीस', 'बयालीस', 'तैंतालीस', 'चवालीस', 'पैंतालीस', 'छियालीस', 'सैंतालीस', 'अड़तालीस', 'उनचास',
  'पचास', 'इक्यावन', 'बावन', 'तिरपन', 'चौवन', 'पचपन', 'छप्पन', 'सत्तावन', 'अट्ठावन', 'उनसठ',
  'साठ', 'इकसठ', 'बासठ', 'तिरसठ', 'चौंसठ', 'पैंसठ', 'छियासठ', 'सड़सठ', 'अड़सठ', 'उनहत्तर',
  'सत्तर', 'इकहत्तर', 'बहत्तर', 'तिहत्तर', 'चौहत्तर', 'पचहत्तर', 'छिहत्तर', 'सतहत्तर', 'अठहत्तर', 'उन्नासी',
  'अस्सी', 'इक्यासी', 'बयासी', 'तिरासी', 'चौरासी', 'पचासी', 'छियासी', 'सत्तासी', 'अट्ठासी', 'नवासी',
  'नब्बे', 'इक्यानवे', 'बानवे', 'तिरानवे', 'चौरानवे', 'पंचानवे', 'छियानवे', 'सत्तानवे', 'अट्ठानवे', 'निन्यानवे',
]
const HINDI_DIGITS = '०१२३४५६७८९'

function asciiDigits(value) {
  return String(value).replace(/[०-९]/g, (digit) => String(HINDI_DIGITS.indexOf(digit)))
}

function underHundred(value, hindi) {
  if (value < 20) return (hindi ? HI_ONES : EN_ONES)[value]
  const tens = Math.floor(value / 10)
  const remainder = value % 10
  if (!hindi) return `${EN_TENS[tens]}${remainder ? `-${EN_ONES[remainder]}` : ''}`
  return HI_20_TO_99[value - 20] || HI_TENS[tens]
}

function underThousand(value, hindi) {
  if (value < 100) return underHundred(value, hindi)
  const hundreds = Math.floor(value / 100)
  const remainder = value % 100
  const prefix = hindi ? `${HI_ONES[hundreds]} सौ` : `${EN_ONES[hundreds]} hundred`
  return remainder ? `${prefix} ${underHundred(remainder, hindi)}` : prefix
}

function numberToWords(value, hindi) {
  const number = Number(value)
  if (!Number.isSafeInteger(number) || number < 0 || number > 999999999999) return String(value)
  if (number < 1000) return underThousand(number, hindi)

  const crore = Math.floor(number / 10000000)
  const lakh = Math.floor((number % 10000000) / 100000)
  const thousand = Math.floor((number % 100000) / 1000)
  const remainder = number % 1000
  const parts = []
  if (crore) parts.push(`${numberToWords(crore, hindi)} ${hindi ? 'करोड़' : 'crore'}`)
  if (lakh) parts.push(`${numberToWords(lakh, hindi)} ${hindi ? 'लाख' : 'lakh'}`)
  if (thousand) parts.push(`${numberToWords(thousand, hindi)} ${hindi ? 'हज़ार' : 'thousand'}`)
  if (remainder) parts.push(underThousand(remainder, hindi))
  return parts.join(' ')
}

function speechLanguage(language, text) {
  if (language === 'hi' || /[\u0900-\u097f]/u.test(text)) return 'hi'
  if (language !== 'hinglish') return 'en'
  return /\b(?:hai|hain|hoon|nahi|nahin|mein|mujhe|mera|meri|aap|namaste|bataiye)\b/i.test(text) ? 'hi' : 'en'
}

function formatMoney(match, rawNumber, hindi) {
  const number = Number(asciiDigits(rawNumber).replaceAll(',', ''))
  if (!Number.isSafeInteger(number)) return `${match.replace('₹', '')} ${hindi ? 'रुपये' : 'rupees'}`
  return `${numberToWords(number, hindi)} ${hindi ? 'रुपये' : 'rupees'}`
}

function formatPercentage(_match, rawNumber, hindi) {
  const numeric = asciiDigits(rawNumber).replaceAll(',', '')
  const number = Number(numeric)
  const words = Number.isSafeInteger(number) ? numberToWords(number, hindi) : numeric
  return `${words} ${hindi ? 'प्रतिशत' : 'percent'}`
}

export function formatSpeechText(input, language = 'en') {
  if (typeof input !== 'string' || !input.trim()) return ''
  const style = speechLanguage(language, input)
  const hindi = style === 'hi'
  let text = input
    .replace(/```[^\n]*\n([\s\S]*?)```/g, '$1')
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/\[([^\]]+)\]\((?:https?:\/\/)?[^)]*\)/g, '$1')
    .replace(/https?:\/\/\S+|www\.\S+/gi, hindi ? 'लिंक' : 'link')
    .replace(/\[(?:source|स्रोत)\s*([\w-]+)\]/gi, hindi ? 'स्रोत $1' : 'source $1')
    .replace(/^\s{0,3}#{1,6}\s*/gm, '')
    .replace(/^\s*(?:[-*+]\s+|\d+[.)]\s+)/gm, '')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/__([^_]+)__/g, '$1')
    .replace(/~~([^~]+)~~/g, '$1')
    .replace(/(?<!\w)\*([^*]+)\*(?!\w)/g, '$1')

  text = text.replace(/(?:₹|INR\s?)([०-९\d][०-९\d,]*(?:\.\d+)?)/gi, (match, number) => formatMoney(match, number, hindi))
  text = text.replace(/([०-९\d][०-९\d,]*(?:\.\d+)?)\s*%/g, (match, number) => formatPercentage(match, number, hindi))
  text = text
    .replace(/\be\.g\./gi, hindi ? 'उदाहरण के लिए' : 'for example')
    .replace(/\bi\.e\./gi, hindi ? 'अर्थात' : 'that is')
    .replace(/\betc\./gi, hindi ? 'आदि' : 'and so on')
    .replace(/[•▪◦]/g, ', ')
    .replace(/[|_~^]+/g, ' ')
    .replace(/\s+([,.;!?।])/g, '$1')
    .replace(/([,;:])\s*/g, '$1 ')
    .replace(/[ \t]+/g, ' ')
    .replace(/\n\s*\n+/g, '. ')
    .replace(/\n/g, ', ')
    .replace(/\s{2,}/g, ' ')
    .trim()

  return text
}
