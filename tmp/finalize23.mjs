import fs from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {finalizePresentation} from 'file:///C:/Users/Admin/.codex/plugins/cache/openai-primary-runtime/presentations/26.1214.11506/skills/presentations/container_tools/artifact_tool_utils.mjs';
const skill='C:/Users/Admin/.codex/plugins/cache/openai-primary-runtime/presentations/26.1214.11506/skills/presentations';
const source='C:/Users/Admin/Downloads/23.pptx';
const v2=process.argv.includes('--v2');
await fs.mkdir('D:/GK_ATBMHT/results/deliverables',{recursive:true});
const result=await finalizePresentation({
 workspaceDir:'D:/GK_ATBMHT',
 candidatePath:'D:/GK_ATBMHT/tmp/'+(v2?'deck23_v2':'deck23')+'/candidate.pptx',
 finalPath:'D:/GK_ATBMHT/results/deliverables/'+(v2?'23_ket_qua_Helper_V2.pptx':'23_bo_sung_ket_qua_train_validation_test.pptx'),
 pythonExecutable:'C:/Users/Admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',
 integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',
 layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',
 sourcePresentationPath:source,
 fontPolicy:{basis:'reference',families:['Arial','Times New Roman','Calibri','Public Sans','Public Sans Bold'],referencePath:source,referenceSha256:createHash('sha256').update(await fs.readFile(source)).digest('hex')},
 requestedSlideCount:18,
 requiredNativeTableOwnerSlides:[13,14],
 requiredNativeChartOwnerSlides:[15],
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--cover-role','preserve','--require-native-table-slide','13','--require-native-table-slide','14'],
 verifyArtifactToolImport:true,
 receiptPath:'D:/GK_ATBMHT/tmp/'+(v2?'deck23_v2':'deck23')+'/final.validation.json',
});
console.log(JSON.stringify(result));
