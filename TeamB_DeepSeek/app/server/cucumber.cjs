module.exports = {
  default: {
    require: [
      'tests/features/steps/health.steps.ts',
      'tests/features/steps/employee.steps.ts',
    ],
    paths: ['tests/features/*.feature'],
    format: ['progress'],
  },
};
