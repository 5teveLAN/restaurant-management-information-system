module.exports = {
  default: {
    require: ['tests/features/steps/**/*.ts'],
    paths: ['tests/features/**/*.feature'],
    // 尚未實作的場景標 @wip；做到哪一批，就在場景上加該批的標籤
    tags: 'not @wip or @batch1',
    format: ['progress'],
  },
};
