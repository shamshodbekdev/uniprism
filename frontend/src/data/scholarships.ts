export interface Scholarship {
  id: string;
  name: string;
  provider: string;
  country: string;
  flag: string;
  amount: string;
  deadline: string; // ISO date
  degree: "Bachelor" | "Master" | "PhD" | "Any";
  fields: string[];
  coverage: "Full" | "Partial" | "Tuition only";
  description: string;
  url: string;
  match_tags: string[]; // For matching with user profile
}

export const SCHOLARSHIPS: Scholarship[] = [
  {
    id: "fulbright",
    name: "Fulbright Foreign Student Program",
    provider: "US Department of State",
    country: "USA",
    flag: "🇺🇸",
    amount: "$50,000 - $80,000 / year",
    deadline: "2027-05-15",
    degree: "Master",
    fields: ["Any"],
    coverage: "Full",
    description:
      "Prestigious US government scholarship for international students to pursue Master's or PhD in the United States. Covers tuition, living expenses, health insurance, and airfare.",
    url: "https://foreign.fulbrightonline.org/",
    match_tags: ["usa", "master", "full"],
  },
  {
    id: "gates-cambridge",
    name: "Gates Cambridge Scholarship",
    provider: "University of Cambridge",
    country: "UK",
    flag: "🇬🇧",
    amount: "£20,000+ / year + full fees",
    deadline: "2026-12-03",
    degree: "PhD",
    fields: ["Any"],
    coverage: "Full",
    description:
      "Full-cost scholarship for outstanding applicants from outside the UK to pursue a postgraduate degree at Cambridge. Named after Bill and Melinda Gates.",
    url: "https://www.gatescambridge.org/",
    match_tags: ["uk", "phd", "full", "prestigious"],
  },
  {
    id: "mext",
    name: "MEXT Japanese Government Scholarship",
    provider: "Government of Japan",
    country: "Japan",
    flag: "🇯🇵",
    amount: "¥143,000 - ¥145,000 / month",
    deadline: "2027-04-20",
    degree: "Bachelor",
    fields: ["STEM", "Humanities"],
    coverage: "Full",
    description:
      "Japanese government scholarship for international students. Covers tuition, monthly stipend, and airfare. Requires Japanese language study.",
    url: "https://www.mext.go.jp/en/policy/education/highered/title02/detail02/sdetail02/1373897.htm",
    match_tags: ["japan", "bachelor", "full", "government"],
  },
  {
    id: "daad",
    name: "DAAD Scholarships",
    provider: "German Academic Exchange Service",
    country: "Germany",
    flag: "🇩🇪",
    amount: "€850 - €1,200 / month",
    deadline: "2027-10-15",
    degree: "Master",
    fields: ["Engineering", "Sciences", "Arts"],
    coverage: "Full",
    description:
      "Germany's largest scholarship organization. Offers a wide range of scholarships for international students at German universities.",
    url: "https://www.daad.de/en/",
    match_tags: ["germany", "master", "full"],
  },
  {
    id: "chevening",
    name: "Chevening Scholarship",
    provider: "UK Government (FCDO)",
    country: "UK",
    flag: "🇬🇧",
    amount: "Full tuition + £1,300/month",
    deadline: "2026-11-05",
    degree: "Master",
    fields: ["Any"],
    coverage: "Full",
    description:
      "UK government's international awards scheme for future leaders. Covers one-year Master's degree in the UK.",
    url: "https://www.chevening.org/",
    match_tags: ["uk", "master", "full", "leadership"],
  },
  {
    id: "erasmus-mundus",
    name: "Erasmus Mundus Joint Masters",
    provider: "European Commission",
    country: "Europe",
    flag: "🇪🇺",
    amount: "€1,400 / month + travel",
    deadline: "2027-01-15",
    degree: "Master",
    fields: ["Any"],
    coverage: "Full",
    description:
      "Prestigious EU-funded scholarship for joint Master's degrees across multiple European universities.",
    url: "https://www.eacea.ec.europa.eu/scholarships/erasmus-mundus-catalogue_en",
    match_tags: ["europe", "master", "full", "multi-country"],
  },
  {
    id: "kaist",
    name: "KAIST Scholarship",
    provider: "KAIST",
    country: "South Korea",
    flag: "🇰🇷",
    amount: "Full tuition + ₩350,000 / month",
    deadline: "2027-03-31",
    degree: "Bachelor",
    fields: ["STEM"],
    coverage: "Full",
    description:
      "KAIST offers full scholarships to outstanding international undergraduate students in STEM fields.",
    url: "https://admission.kaist.ac.kr/intl-undergraduate/",
    match_tags: ["korea", "bachelor", "stem", "full"],
  },
  {
    id: "nyuad",
    name: "NYU Abu Dhabi Full Scholarship",
    provider: "NYU Abu Dhabi",
    country: "UAE",
    flag: "🇦🇪",
    amount: "Full tuition + housing + stipend",
    deadline: "2027-01-01",
    degree: "Bachelor",
    fields: ["Any"],
    coverage: "Full",
    description:
      "Every admitted student to NYUAD receives a full scholarship covering tuition, housing, meals, and travel.",
    url: "https://nyuad.nyu.edu/en/admissions/undergraduate.html",
    match_tags: ["uae", "bachelor", "full", "need-blind"],
  },
  {
    id: "rhodes",
    name: "Rhodes Scholarship",
    provider: "University of Oxford",
    country: "UK",
    flag: "🇬🇧",
    amount: "£18,000+ / year + full fees",
    deadline: "2027-10-05",
    degree: "Master",
    fields: ["Any"],
    coverage: "Full",
    description:
      "World's oldest graduate scholarship. Fully funds postgraduate study at Oxford for outstanding international students.",
    url: "https://www.rhodeshouse.ox.ac.uk/scholarships/",
    match_tags: ["uk", "oxford", "master", "prestigious"],
  },
  {
    id: "mitsloan",
    name: "MIT Sloan Fellows MBA",
    provider: "MIT Sloan",
    country: "USA",
    flag: "🇺🇸",
    amount: "Partial - Full",
    deadline: "2027-01-05",
    degree: "Master",
    fields: ["Business", "Leadership"],
    coverage: "Partial",
    description:
      "One-year MBA for mid-career professionals at MIT Sloan. Merit-based fellowships available.",
    url: "https://mitsloan.mit.edu/mba/sloan-fellows-program",
    match_tags: ["usa", "mba", "leadership"],
  },
];