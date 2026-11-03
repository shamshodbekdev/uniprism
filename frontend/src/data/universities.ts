export interface StudentProfile {
  id: string;
  tag: "green" | "yellow";
  tag_label: string;
  major: string;
  round: string;
  financial_aid: string;
  demographics: string;
  gpa: string;
  sat: string;
  ielts: string;
  toefl?: string;
  ap_exams: string;
  honors: string[];
  activities: string[];
  essays_and_lor: string;
  proof_of_work: string[];
  source_type: string;
}

export interface University {
  qs_rank: number;
  slug: string;
  name: string;
  country: string;
  flag: string;
  profiles: {
    green: StudentProfile;
    yellow: StudentProfile;
  };
}

// ============================================================
// Placeholder factory — quick mock for non-MIT universities
// ============================================================
const placeholder = (
  id: string,
  tag: "green" | "yellow",
  tag_label: string,
  major: string,
): StudentProfile => ({
  id,
  tag,
  tag_label,
  major,
  round: "Regular Decision (RD)",
  financial_aid: "Full Need-Based Aid",
  demographics: "International Applicant",
  gpa: "3.9 / 4.0 (Unweighted)",
  sat: "1520 (Math: 780, EBRW: 740)",
  ielts: "8.0 (L: 8.5, R: 8.5, S: 7.5, W: 7.5)",
  toefl: "115",
  ap_exams: "Calculus BC (5), Physics C (5)",
  honors: [
    "National Olympiad — Gold Medalist",
    "Regional Science Fair — 1st Place",
    "Community Leadership Award",
  ],
  activities: [
    "Founder — STEM Club (150+ students)",
    "Research Intern — University Lab",
    "Volunteer — Local Coding Bootcamp",
  ],
  essays_and_lor:
    "Essay on personal growth through challenging projects; LORs from Math Teacher (10/10), Mentor (9/10).",
  proof_of_work: [
    "Published project on GitHub with active users",
    "Certificate from national competition",
  ],
  source_type: "Public Archive (placeholder)",
});

// ============================================================
// UNIVERSITIES
// ============================================================
export const UNIVERSITIES: University[] = [
  // ==================== MIT (full data) ====================
  {
    qs_rank: 1,
    slug: "mit",
    name: "Massachusetts Institute of Technology",
    country: "USA",
    flag: "🇺🇸",
    profiles: {
      green: {
        id: "#US-MIT-GREEN-01",
        tag: "green",
        tag_label: "Ideal Academic & Olympiad Profile",
        major: "B.S. in Electrical Engineering & Computer Science (EECS)",
        round: "Early Action (EA)",
        financial_aid: "Full Financial Aid ($85,000/yr — Need-based)",
        demographics: "International Applicant",
        gpa: "4.0 / 4.0 (Unweighted) · Class Rank: Top 1%",
        sat: "1580 (Math: 800, EBRW: 780)",
        ielts: "8.5 (L: 9.0, R: 9.0, S: 8.5, W: 7.5)",
        toefl: "118 (R: 30, L: 30, S: 29, W: 29)",
        ap_exams: "Calculus BC (5), Physics C: Mechanics (5), CS A (5)",
        honors: [
          "International Olympiad in Informatics (IOI) — Silver Medalist",
          "National Olympiad in Informatics — Gold Medalist",
          "Asia-Pacific Informatics Olympiad (APIO) — Bronze Medal",
          "Codeforces Master Rank — Top 0.5%",
        ],
        activities: [
          "Founder & Head Coach — Competitive Programming Club (300+ students)",
          "Research Intern — Computational Biology Lab (Protein folding ML)",
          "Creator — Automated Algorithm Judging System (18,000+ submissions)",
        ],
        essays_and_lor:
          "Essay on algorithm debugging resilience; LORs from Math Coach (10/10), Physics Teacher (9/10), Research Mentor (10/10).",
        proof_of_work: [
          "IOI official Silver Medal & certificate",
          "Co-author of research paper in IEEE Student Proceedings",
          "Open-source code testing platform with 18,000+ submissions",
        ],
        source_type: "Reddit r/CollegeResults Verified Public Archive & GitHub",
      },
      yellow: {
        id: "#US-MIT-YELLOW-02",
        tag: "yellow",
        tag_label: "Clutched / Lower-Stats High-Impact Maker",
        major: "B.S. in Mechanical Engineering",
        round: "Regular Decision (RD)",
        financial_aid: "Full Need-Based Aid ($82,000/yr)",
        demographics: "Public High School (Low-Income)",
        gpa: "3.82 / 4.0 (Unweighted) — below MIT average",
        sat: "1490 (Math: 780, EBRW: 710) — below 25th percentile",
        ielts: "7.5 (L: 8.0, R: 8.0, S: 7.0, W: 7.0)",
        ap_exams: "None offered; self-taught Calculus & Physics",
        honors: [
          "Regional Robotics Competition — 1st Place Champion",
          "National Maker Faire — Best Hardware Prototyping Award",
          "Community Innovation Grant — $3,000 Recipient",
        ],
        activities: [
          "Lead Hardware Developer — Low-Cost 3D-Printed Assistive Prosthetics (8 amputees helped)",
          "Chief Engineer — 12-foot Solar Powered River Transport Boat Prototype",
          "Mechanic Assistant — Family Repair Shop (15 hrs/week)",
        ],
        essays_and_lor:
          "Essay on learning mechanics fixing tractor gearboxes; MIT Maker Portfolio submitted; LORs from Physics Teacher (10/10), Workshop Mentor (10/10).",
        proof_of_work: [
          "8 custom 3D-printed prosthetic hands deployed + $3,000 grant documentation",
          "MIT Maker Portfolio CAD designs & stress-test documentation",
        ],
        source_type: "MIT Admissions Maker Portfolio Case Study & Reddit Archive",
      },
    },
  },

  // ==================== 2. Imperial College London ====================
  {
    qs_rank: 2,
    slug: "imperial",
    name: "Imperial College London",
    country: "UK",
    flag: "🇬🇧",
    profiles: {
      green: placeholder("#UK-ICL-GREEN-01", "green", "Strong STEM Profile", "BEng in Computing"),
      yellow: placeholder("#UK-ICL-YELLOW-02", "yellow", "Clutched via Research", "BEng in Biomedical Engineering"),
    },
  },

  // ==================== 3. University of Oxford ====================
  {
    qs_rank: 3,
    slug: "oxford",
    name: "University of Oxford",
    country: "UK",
    flag: "🇬🇧",
    profiles: {
      green: placeholder("#UK-OXF-GREEN-01", "green", "Tutorial-Ready Scholar", "BA in Philosophy, Politics & Economics"),
      yellow: placeholder("#UK-OXF-YELLOW-02", "yellow", "Clutched via Interview", "BA in History"),
    },
  },

  // ==================== 4. Harvard University ====================
  {
    qs_rank: 4,
    slug: "harvard",
    name: "Harvard University",
    country: "USA",
    flag: "🇺🇸",
    profiles: {
      green: placeholder("#US-HRV-GREEN-01", "green", "Well-Rounded Leader", "AB in Economics"),
      yellow: placeholder("#US-HRV-YELLOW-02", "yellow", "Clutched via Essay", "AB in English"),
    },
  },

  // ==================== 5. University of Cambridge ====================
  {
    qs_rank: 5,
    slug: "cambridge",
    name: "University of Cambridge",
    country: "UK",
    flag: "🇬🇧",
    profiles: {
      green: placeholder("#UK-CAM-GREEN-01", "green", "Tripos-Ready Scholar", "BA in Natural Sciences"),
      yellow: placeholder("#UK-CAM-YELLOW-02", "yellow", "Clutched via Research", "BA in Engineering"),
    },
  },

  // ==================== 6. Stanford University ====================
  {
    qs_rank: 6,
    slug: "stanford",
    name: "Stanford University",
    country: "USA",
    flag: "🇺🇸",
    profiles: {
      green: placeholder("#US-STF-GREEN-01", "green", "Innovator Profile", "BS in Computer Science"),
      yellow: placeholder("#US-STF-YELLOW-02", "yellow", "Clutched via Startup", "BS in Symbolic Systems"),
    },
  },

  // ==================== 7. ETH Zurich ====================
  {
    qs_rank: 7,
    slug: "eth",
    name: "ETH Zurich",
    country: "Switzerland",
    flag: "🇨🇭",
    profiles: {
      green: placeholder("#CH-ETH-GREEN-01", "green", "Research-First Profile", "BSc in Computer Science"),
      yellow: placeholder("#CH-ETH-YELLOW-02", "yellow", "Clutched via Olympiad", "BSc in Physics"),
    },
  },

  // ==================== 8. NUS Singapore ====================
  {
    qs_rank: 8,
    slug: "nus",
    name: "National University of Singapore",
    country: "Singapore",
    flag: "🇸🇬",
    profiles: {
      green: placeholder("#SG-NUS-GREEN-01", "green", "Top Regional Profile", "BComp in Computer Science"),
      yellow: placeholder("#SG-NUS-YELLOW-02", "yellow", "Clutched via Leadership", "BBA in Business Analytics"),
    },
  },

  // ==================== 9. UCL ====================
  {
    qs_rank: 9,
    slug: "ucl",
    name: "University College London",
    country: "UK",
    flag: "🇬🇧",
    profiles: {
      green: placeholder("#UK-UCL-GREEN-01", "green", "Strong Academic Profile", "BSc in Economics"),
      yellow: placeholder("#UK-UCL-YELLOW-02", "yellow", "Clutched via Portfolio", "BSc in Architecture"),
    },
  },

  // ==================== 10. Caltech ====================
  {
    qs_rank: 10,
    slug: "caltech",
    name: "California Institute of Technology",
    country: "USA",
    flag: "🇺🇸",
    profiles: {
      green: placeholder("#US-CIT-GREEN-01", "green", "Pure Science Profile", "BS in Physics"),
      yellow: placeholder("#US-CIT-YELLOW-02", "yellow", "Clutched via Research", "BS in Mathematics"),
    },
  },
];