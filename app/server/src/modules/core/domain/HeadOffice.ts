export interface HeadOfficeProps {
  headOfficeId: number;
  name: string;
}

/** D001 HeadOffice 總部 */
export class HeadOffice {
  headOfficeId: number;
  name: string;

  constructor({ headOfficeId, name }: HeadOfficeProps) {
    this.headOfficeId = headOfficeId;
    this.name = name;
  }

  updateHeadOfficeName(name: string): void {
    this.name = name;
  }

  toJSON() {
    return { headOfficeId: this.headOfficeId, name: this.name };
  }
}
