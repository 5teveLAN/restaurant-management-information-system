/** D001 HeadOffice 總部 */
export class HeadOffice {
  constructor({ headOfficeId, name }) {
    this.headOfficeId = headOfficeId;
    this.name = name;
  }

  updateHeadOfficeName(name) {
    this.name = name;
  }

  toJSON() {
    return { headOfficeId: this.headOfficeId, name: this.name };
  }
}
