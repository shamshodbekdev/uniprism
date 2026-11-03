export interface Deadline {
  university_slug: string;
  university_name: string;
  country: string;
  country_code: string;
  rounds: {
    ea?: string;
    ed?: string;
    rd: string;
    rd_financial_aid?: string;
  };
}

export const DEADLINES: Deadline[] = [
  { university_slug: "mit", university_name: "Massachusetts Institute of Technology", country: "USA", country_code: "US", rounds: { ea: "2026-11-01", rd: "2027-01-04", rd_financial_aid: "2027-02-15" } },
  { university_slug: "harvard", university_name: "Harvard University", country: "USA", country_code: "US", rounds: { ea: "2026-11-01", rd: "2027-01-01", rd_financial_aid: "2027-02-01" } },
  { university_slug: "stanford", university_name: "Stanford University", country: "USA", country_code: "US", rounds: { ea: "2026-11-01", rd: "2027-01-05", rd_financial_aid: "2027-02-15" } },
  { university_slug: "caltech", university_name: "California Institute of Technology", country: "USA", country_code: "US", rounds: { ea: "2026-11-01", rd: "2027-01-03", rd_financial_aid: "2027-02-01" } },
  { university_slug: "yale", university_name: "Yale University", country: "USA", country_code: "US", rounds: { ea: "2026-11-01", rd: "2027-01-02" } },
  { university_slug: "princeton", university_name: "Princeton University", country: "USA", country_code: "US", rounds: { ea: "2026-11-01", rd: "2027-01-01" } },
  { university_slug: "columbia", university_name: "Columbia University", country: "USA", country_code: "US", rounds: { ea: "2026-11-01", rd: "2027-01-01" } },
  { university_slug: "uchicago", university_name: "University of Chicago", country: "USA", country_code: "US", rounds: { ea: "2026-11-01", rd: "2027-01-02" } },
  { university_slug: "oxford", university_name: "University of Oxford", country: "UK", country_code: "GB", rounds: { ed: "2026-10-15", rd: "2027-01-15" } },
  { university_slug: "cambridge", university_name: "University of Cambridge", country: "UK", country_code: "GB", rounds: { ed: "2026-10-15", rd: "2027-01-15" } },
  { university_slug: "imperial", university_name: "Imperial College London", country: "UK", country_code: "GB", rounds: { rd: "2027-01-15" } },
  { university_slug: "ucl", university_name: "University College London", country: "UK", country_code: "GB", rounds: { rd: "2027-01-15" } },
  { university_slug: "eth", university_name: "ETH Zurich", country: "Switzerland", country_code: "CH", rounds: { rd: "2026-12-15" } },
  { university_slug: "nus", university_name: "National University of Singapore", country: "Singapore", country_code: "SG", rounds: { rd: "2027-02-28" } },
  { university_slug: "toronto", university_name: "University of Toronto", country: "Canada", country_code: "CA", rounds: { ea: "2026-11-07", rd: "2027-01-15" } },
  { university_slug: "mcgill", university_name: "McGill University", country: "Canada", country_code: "CA", rounds: { rd: "2027-01-15" } },
];