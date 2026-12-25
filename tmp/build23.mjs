import fs from 'node:fs/promises';
import {FileBlob, PresentationFile} from '@oai/artifact-tool';
import {makeSpeakerNotesParagraphs,applyPresentationChartFont} from 'file:///C:/Users/Admin/.codex/plugins/cache/openai-primary-runtime/presentations/26.1214.11506/skills/presentations/container_tools/artifact_tool_utils.mjs';

const V2=process.argv.includes('--v2');
const OUT='D:/GK_ATBMHT/tmp/'+(V2?'deck23_v2':'deck23');
const facts=JSON.parse(await fs.readFile(OUT+'/facts.json','utf8'));
const deck=await PresentationFile.importPptx(await FileBlob.load('C:/Users/Admin/Downloads/23.pptx'));
const originalSlides=[...deck.slides.items];
const RED='#D91209',NAVY='#102C62',INK='#151515',BLUE='#4472C4';
const fmt=(n,d=4)=>n.toFixed(d).replace('.',',');
function text(slide,name,value,x,y,w,h,size=16,color=INK,bold=false,align='left'){
  const shape=slide.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
  shape.text=value;
  shape.text.style={typeface:'Arial',fontSize:`${size}pt`,color,bold,alignment:align,verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};
  return shape;
}
async function newSlide(title,subtitle){
  const slide=originalSlides[9].duplicate();
  const records=(await deck.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.kind','elements.name','elements.text']})).records;
  const index=deck.slides.items.findIndex(s=>s.id===slide.id);
  const record=records.find(r=>r.index===index);
  const titleRecord=record.elements.find(e=>e.text==='Thực nghiệm – Nguồn dữ liệu');
  if(!titleRecord)throw new Error('Missing copied title: '+JSON.stringify(record));
  deck.delete(record.elements.filter(e=>e.id!==titleRecord.id));
  const header=deck.resolve(titleRecord.id);header.name='Title';header.text=title;
  header.text.style={typeface:'Arial',fontSize:'29pt',color:RED,bold:true,alignment:'center',insets:0};
  header.position={left:24,top:23,width:1232,height:56};
  text(slide,'Subtitle',subtitle,44,105,1192,50,19,NAVY,true);
  return slide;
}
function table(slide,values,x,y,width,height,widths,fontSize=17){
  const tab=slide.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width,height,columnWidths:widths,values});
  tab.styleOptions={headerRow:true,bandedRows:false};
  tab.borders.assign({style:'solid',fill:'#B9C2D1',width:.75});
  values.forEach((row,r)=>{
    tab.rows[r].height=height/values.length;
    row.forEach((value,c)=>{
      const cell=tab.getCell(r,c);cell.fill=r===0?BLUE:(r%2===1?'#EAEAEA':'#FFFFFF');
      cell.text.style={typeface:'Arial',fontSize:`${fontSize}pt`,color:r===0?'#FFFFFF':INK,bold:r===0||c===0,alignment:c===0?'left':'center',verticalAlignment:'middle',insets:10};
    });
  });
  return tab;
}
function footer(slide,content){
  const foot=text(slide,'Source footnote',content,44,665,1192,36,10.5,'#444444',false,'center');
  foot.text.italic=true;
}
function notes(slide,cues,sources){slide.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}

const setup=await newSlide('Thực nghiệm bổ sung – Chia dữ liệu theo thời gian','Tỷ lệ mục tiêu 70% train, 15% validation, 15% test, giữ nguyên ngày UTC');
table(setup,[['Tập','Khoảng ngày năm 2019','Số ngày','Số dòng','Vai trò'],
 ['Train','01/01 – 12/09','255','12.240','Học 5 hồ sơ Bayes'],
 ['Validation','13/09 – 06/11','55','2.640',V2?'Chọn ngưỡng Helper V2':'Đánh giá trung gian'],
 ['Test','07/11 – 31/12','55','2.640','Đánh giá cuối cùng']],44,175,1192,248,[150,310,140,160,432],16.5);
text(setup,'Panel heading','Mô hình học từ train',44,466,555,40,19,NAVY,true);
text(setup,'Training protocol',V2?'Giữ mô hình Bayes và giá tham chiếu từ train.\nValidation chọn ngưỡng 0,18°C, cửa sổ 4 mốc.\nKhóa cấu hình trước khi đánh giá test.':'Học toàn bộ các dòng thuộc lịch của từng hồ sơ.\nGiá tham chiếu từ train: 9,177 pence/kWh.\nGiữ cố định mô hình và ngưỡng khi đánh giá.',44,516,557,111,16);
text(setup,'Panel heading','Dữ liệu và quy mô đánh giá',655,466,581,40,19,NAVY,true);
text(setup,'Synthetic data disclosure','Giá điện thực, nhiệt độ và tấn công mô phỏng.\nChạy đủ 365 ngày với 9 tình huống mỗi ngày.\nTổng cộng 3.285 lượt, chế độ Helper đầy đủ.',655,516,581,111,16);
footer(setup,'Nguồn: Nhóm nghiên cứu, dữ liệu London 2019 và đánh giá bổ sung. Tỷ lệ thực tế: 69,86% / 15,07% / 15,07%.');
notes(setup,[
 'Đây là thực nghiệm bổ sung, tách biệt với minh họa bốn thao tác và benchmark 100 ngày ở phần trước.',
 'Năm hồ sơ lần lượt học 3.060, 1.530, 3.570, 2.550 và 1.530 quan sát train. Không học thêm dữ liệu validation/test.',
 V2?'Giữ nguyên mô hình train và dữ liệu mô phỏng của baseline. V2 chọn từ 39 cấu hình trên validation với giới hạn báo động giả 5% trên từng nhóm không tấn công. Cấu hình chốt là ngưỡng 0,18°C, cửa sổ bốn mốc.':'Nhiệt độ mục tiêu theo quy luật tuyến tính cố định với nhiễu Gaussian SD 0,20°C. Validation chỉ dùng đánh giá, chưa chọn lại ngưỡng.',
 'Train là đánh giá trong mẫu. Validation và test là ngoài mẫu. Các kịch bản tấn công cập nhật bản sao mô hình rồi bỏ, không thay đổi mô hình nền.'
],['data/splits/manifest.json: thời gian, số dòng, số ngày, price_ref_train=9.177.','results/chia_tap/cau_hinh.json: cấu hình và tổng số lượt.','results/chia_tap/mo_hinh_train.json: training_rows của từng profile.']);

const regression=await newSlide('Thực nghiệm bổ sung – Dự đoán nhiệt độ','Sai số giữa ba tập tương đương trong thiết lập mô phỏng');
const regRows=[['Tập','MAE (°C)','RMSE (°C)','R²'],...facts.regression.map(r=>[r.split==='train'?'Train':r.split==='test'?'Test':'Validation',fmt(r.mae_c),fmt(r.rmse_c),fmt(r.r2)])];
table(regression,regRows,44,197,750,292,[210,180,180,180],18);
text(regression,'Panel heading','Đánh giá ngoài mẫu',844,188,392,40,19,NAVY,true);
text(regression,'Out-of-sample interpretation',V2?'Mô hình train giữ nguyên. Cải tiến nằm ở bộ phát hiện Helper V2, nên các chỉ số hồi quy không đổi.':'MAE của validation và test gần với train. Kết quả này áp dụng cho nhãn nhiệt độ mô phỏng hiện tại.',844,242,392,129,16);
text(regression,'Panel heading','Phạm vi kết luận',844,404,392,40,19,NAVY,true);
text(regression,'Scope interpretation','R² đo mức giải thích biến thiên. Cần dữ liệu nhiệt độ đo thực để kiểm chứng khả năng dự đoán khi triển khai.',844,458,392,135,16);
text(regression,'Evaluation protocol',V2?`Helper V2 phát hiện A1–A3: train ${fmt(facts.v2overview.find(r=>r.split==='train').detected_attack_pct,2)}%, validation ${fmt(facts.v2overview.find(r=>r.split==='validation').detected_attack_pct,2)}%, test ${fmt(facts.v2overview.find(r=>r.split==='test').detected_attack_pct,2)}%.`:'Train: đánh giá trong mẫu. Validation/test: giữ nguyên mô hình đã học từ train.',44,552,750,71,16,NAVY);
footer(regression,'Nguồn: Nhóm nghiên cứu, đánh giá bổ sung trên 17.520 mốc giá điện. Nhiệt độ mục tiêu mô phỏng, nhiễu SD 0,20°C.');
notes(regression,[
 'R² trên test bằng 0,9341 là chỉ số hồi quy, không diễn giải thành tỷ lệ dự đoán đúng 93,41%.',
 'MAE của ba tập lần lượt 0,158707; 0,160467; 0,158318°C. Sai số gần mức nhiễu nhãn mô phỏng đã đặt.',
 'Cùng quy luật sinh nhãn áp dụng cho cả ba tập. Vì vậy chưa thể dùng kết quả để kết luận hiệu quả với sở thích hoặc nhiệt độ thực.',
 'Mô hình giữ noise variance 0,25°C² theo mã gốc. Nhãn mô phỏng có variance 0,04°C², nên khoảng dự đoán 95% bao phủ 100% ở lượt chạy này.'
],['results/chia_tap/hoi_quy_cac_tap.csv: rows, mae_c, rmse_c, r2.','results/chia_tap/train/du_doan.csv; validation/du_doan.csv; test/du_doan.csv.','src/danh_gia_cac_tap.py: synthetic_labels, fit_profiles, regression_scores.']);

const attacks=await newSlide(V2?'Helper V2 – Cải thiện phát hiện trên test':'Thực nghiệm bổ sung – Phát hiện tấn công',V2?'Tỷ lệ gộp A1–A3 tăng từ 35,76% lên 99,39% với cùng dữ liệu và mức tấn công':'A3 đạt 100%, A1/A2 còn hạn chế với cấu hình hiện tại');
text(attacks,'Panel heading','Tỷ lệ phát hiện theo loại tấn công',44,170,762,38,19,NAVY,true);
const chart=attacks.charts.add('bar',{
 position:{left:44,top:226,width:770,height:376},titlePlacement:'none',
 categories:['A1','A2','A3'],
 series:V2?['baseline','v2'].map((engine,i)=>({name:i===0?'Baseline':'Helper V2',values:['A1','A2','A3'].map(kind=>facts.comparison.find(r=>r.split==='test'&&r.case===kind)['detected_pct_'+engine]/100),valuesFormatCode:'0.00%',fill:[BLUE,'#70AD47'][i]})):['train','validation','test'].map((split,i)=>({name:split==='train'?'Train':split==='test'?'Test':'Validation',values:['A1','A2','A3'].map(kind=>facts.attacks.find(r=>r.split===split&&r.case===kind).detected_pct/100),valuesFormatCode:'0.00%',fill:[BLUE,'#ED7D31','#70AD47'][i]})),
 hasLegend:true,legend:{position:'top',overlay:false,textStyle:{typeface:'Arial',fontSize:'13pt',color:INK}},
 barOptions:{direction:'column',grouping:'clustered',gapWidth:135,overlap:0},
 chartFill:'#FFFFFF',chartLine:{style:'solid',fill:'none',width:0},plotAreaFill:'#FFFFFF',
 xAxis:{textStyle:{typeface:'Arial',fontSize:'15pt',color:NAVY},majorGridlines:null,line:{style:'solid',fill:'#B9C2D1',width:.75}},
 yAxis:{min:0,max:1.12,majorUnit:.2,numberFormatCode:'0%',textStyle:{typeface:'Arial',fontSize:'12pt',color:INK},majorGridlines:{style:'solid',fill:'#DDE3EB',width:.75},line:{style:'solid',fill:'none',width:0}},
 dataLabels:{showValue:true,showLegendKey:false,showCategoryName:false,showSeriesName:false,showPercent:false,showBubbleSize:false,position:'outEnd',numberFormatCode:'0.0%',numberFormatSourceLinked:false,textStyle:{typeface:'Arial',fontSize:'11pt',color:INK}},
});
applyPresentationChartFont(chart,{fontFamily:'Arial'});
chart.xAxis.textStyle={typeface:'Arial',fontSize:'15pt',color:NAVY};
chart.yAxis.textStyle={typeface:'Arial',fontSize:'12pt',color:INK};
chart.legend={textStyle:{typeface:'Arial',fontSize:'13pt',color:INK}};
chart.dataLabels.textStyle={typeface:'Arial',fontSize:'11pt',color:INK};
text(attacks,'Panel heading','Kết quả trên test',850,170,386,40,19,NAVY,true);
text(attacks,'Test counts',V2?'A1: phát hiện 55/55 lượt.\nA2: phát hiện 54/55 lượt.\nA3: phát hiện 55/55 lượt.\nBáo động giả: 0/165 lượt không tấn công.':'A1: phát hiện 1/55 lượt.\nA2: phát hiện 3/55 lượt.\nA3: phát hiện 55/55 lượt.\nBáo động giả A0: 0/55 lượt.',850,224,386,151,16);
text(attacks,'Panel heading',V2?'Cải tiến và giới hạn':'Giới hạn của ngưỡng',850,410,386,40,19,NAVY,true);
text(attacks,'Detection limitation',V2?'Nhận biết chuỗi nhập thấp. Bù thay đổi sở thích từ log và theo dõi độ lệch kéo dài. Đầu độc mức nhẹ: phát hiện 1/55 lượt.':'Mỗi hồ sơ đã học hàng nghìn quan sát. Các đợt chèn ít dữ liệu thường chưa tạo sai lệch đủ ngưỡng 2°C để xác nhận tấn công.',850,464,386,145,16);
footer(attacks,V2?'Nguồn: Nhóm nghiên cứu, đánh giá Helper V2. Test có 55 lượt mỗi loại A1–A3. Kết quả mô phỏng, cấu hình chọn trên validation.':'Nguồn: Nhóm nghiên cứu, thực nghiệm mô phỏng bổ sung. Mỗi loại tấn công: 255 lượt train, 55 validation và 55 test.');
notes(attacks,V2?[
 'Giữ nguyên mô hình, giá, ngày, seed, cường độ tấn công và cách chấm của baseline. Không thay nhãn hoặc loại ngày để tăng tỷ lệ.',
 'Test: A1 tăng từ 1/55 lên 55/55. A2 tăng từ 3/55 lên 54/55. A3 giữ 55/55. Tổng 164/165 = 99,3939%, so với 59/165 = 35,7576% của baseline.',
 'Ba nhóm không tấn công: A0, N_PRICE, N_CHANGE, mỗi nhóm 55 lượt test. Báo động giả 0/165. Các tình huống thiếu nguồn giá, thiếu checkpoint và đầu độc nhẹ vẫn có trong bảng đủ chín tình huống.',
 'V2 dùng checkpoint mean/covariance và log thao tác có trước thời điểm quan sát để bù thay đổi sở thích. Không truyền mô hình hiện tại ẩn, đường sạch hoặc nhãn tấn công vào detector.',
 'Cấu hình chọn trên validation: ngưỡng 0,18°C với trung bình bốn mốc cùng profile. Chốt trước khi chạy test. Test của baseline đã được xem trong quá trình phát triển, nên cần tập ngoài mới cho kiểm chứng nghiên cứu độc lập.',
 'Các tỷ lệ mô phỏng vượt baseline cùng giao thức. Bài báo đo hành vi người dùng thực địa, nên chưa thể suy ra V2 giúp người dùng thực hiện tốt hơn.'
]:[
 'A1: train 0/255, validation 0/55, test 1/55. A2: train 9/255, validation 4/55, test 3/55. A3: train 255/255, validation 55/55, test 55/55.',
 'Tỷ lệ phát hiện gộp đều A1/A2/A3: train 34,51%, validation 35,76%, test 35,76%. Tỷ lệ khôi phục tình cờ bằng tỷ lệ phát hiện trong lượt chạy này.',
 'Báo động giả A0: train 0/255, validation 0/55, test 0/55. Các tình huống thay đổi sở thích và thiếu nguồn tin có bảng riêng, không gộp vào A0.',
 'Khác benchmark trước, mô hình này học toàn bộ train thay vì 16 quan sát sinh ngẫu nhiên cho mỗi hồ sơ của từng lượt thử. Vì vậy tác động của 24–120 quan sát tấn công có thể nhỏ hơn.',
 'Khôi phục cần phát hiện, chọn đúng hành động và MAE sau hành động ≤0,5°C, giảm so với không xử lý trên cùng cửa sổ.',
 'Các nguồn giá và checkpoint đều là nguồn tin cậy giả định trong mô phỏng. 100% A3 chưa chứng minh khả năng bảo vệ thiết bị thực.'
],V2?['results/helper_v2_final/so_sanh_baseline_v2.csv: detected_pct_baseline và detected_pct_v2.','results/helper_v2_final/bao_dong_gia.csv: A0/N_PRICE/N_CHANGE.','results/helper_v2_final/selected_config.json và protocol.json: cấu hình chốt và kiểm tra ghép cặp đầu vào.']:['results/chia_tap/tong_hop_tan_cong.csv: mode=full, cases A1/A2/A3, detected_pct.','results/chia_tap/tong_quan_cac_tap.csv: các tỷ lệ gộp và báo động giả A0.','results/chia_tap/tung_luot_tan_cong.csv: từng lượt thử để đối chiếu.']);

// Keep the earlier benchmark visibly distinct from the supplementary evaluation.
const oldBenchmark=originalSlides[11].shapes.items.find(s=>s.name==='TextBox 1');
oldBenchmark.text='Benchmark ban đầu: 100 ngày kiểm thử';
const conclusion=originalSlides[13];
const replacements={
 'TextBox 3':'Bài báo đo hành vi người dùng. Benchmark ban đầu khôi phục A3 98/100 lượt, thực nghiệm bổ sung đạt 55/55 trên test. Các phép đo khác nhau nên chưa thể kết luận giao diện mới giúp người dùng xử lý tốt hơn.',
 'TextBox 5':V2?'V2 dùng nhiệt độ mô phỏng, chưa kiểm chứng bằng nhiệt độ thực. Đầu độc mức nhẹ chỉ phát hiện 1/55 lượt trên test. Nhóm chưa có kết quả A/B đã xác minh.':'Đánh giá bổ sung dùng nhiệt độ mô phỏng, chưa kiểm chứng bằng nhiệt độ thực. Khảo sát thiếu dữ liệu để chạy lại đầy đủ Helper gốc. Nhóm chưa có kết quả A/B đã xác minh.',
 'TextBox 7':V2?'So với baseline cùng điều kiện, Helper V2 tăng tỷ lệ phát hiện A1–A3 trên test từ 35,76% lên 99,39%. Nhóm cần đánh giá thêm các mức đầu độc và kiểm chứng giao diện với người dùng thực.':'Nguồn giá tham chiếu giúp nhận biết A3. Với mô hình học toàn bộ train, A1/A2 thường chưa vượt ngưỡng 2°C. Nhóm cần cải thiện khả năng phát hiện và đánh giá giao diện với người dùng thực.'
};
for(const shape of conclusion.shapes.items)if(replacements[shape.name])shape.text=replacements[shape.name];
conclusion.speakerNotes.text=makeSpeakerNotesParagraphs({cues:['Phân biệt kết quả benchmark 100 ngày với đánh giá bổ sung trên ba tập. Các kết quả đều mô phỏng, còn số liệu bài báo là hành vi người tham gia.'],sources:['results/helper_cai_tien/tong_hop.csv: benchmark cũ.','results/chia_tap/KET_QUA.md: thực nghiệm bổ sung và giới hạn.']});
const newSlides=[setup,regression,attacks];
deck.slides.reorder([...originalSlides.slice(0,12),...newSlides,...originalSlides.slice(12)].map(s=>s.id));
for(const [i,slide] of deck.slides.items.entries()){
  const png=await slide.export({format:'png',scale:1});
  await fs.writeFile(OUT+`/draft-${i+1}.png`,new Uint8Array(await png.arrayBuffer()));
}
await fs.writeFile(OUT+'/draft.inspect.ndjson',(await deck.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.name','elements.text','elements.position','elements.style','notes.text']})).ndjson);
await (await PresentationFile.exportPptx(deck)).save(OUT+'/candidate.pptx');
console.log('Saved 18-slide candidate with supplementary slides 13-15.');
