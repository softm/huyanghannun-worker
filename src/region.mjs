// Canonical search regions; preserve sourceRegion and address at ingestion.
const prefixes = {
  '경기':'경기도','강원':'강원특별자치도','강원도':'강원특별자치도',
  '충북':'충청북도','충남':'충청남도','전북':'전북특별자치도','전라북도':'전북특별자치도',
  '전남':'전남광주통합특별시','전라남도':'전남광주통합특별시',
  '경북':'경상북도','경남':'경상남도','제주':'제주특별자치도','제주도':'제주특별자치도',
  '서울':'서울특별시','인천':'인천광역시','부산':'부산광역시','울산':'울산광역시',
  '대구':'대구광역시','대전':'대전광역시','광주':'전남광주통합특별시','광주광역시':'전남광주통합특별시','광주특별시':'전남광주통합특별시','세종':'세종특별자치시'
};
export function normalizeRegion(value) {
  const region = String(value ?? '').normalize('NFKC').trim();
  return Object.hasOwn(prefixes,region) ? prefixes[region] : region;
}
