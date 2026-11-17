# Day-1 真模型冒煙測試（Assignment 3 package 2）

模型：qwen3:8b；端點：http://127.0.0.1:11434；RS_ADVICE_VERIFY=1；資料庫為暫存目錄，不影響 runtime/。

## 排程（schedule）
- HTTP 狀態：200；耗時：137.07s
- reasoning 狀態：success；reply_source：llm_phrased
- advice_verify.status：extraction_invalid；rounds：0；llm_calls：1；pipeline elapsed_s：101.196；final_candidate：original；m7_passed：True
- 回覆前 400 字：

  > ### 核心問題   評估目前的排程是否能在12天內完成，如果不行，要提出應對方案。  ---  ### 已知事實   - **任務A**：需要5天   - **任務B**：需要9天，必須等任務A完成才能開始   - **最終交期**：12天   - **供應商交期（supplier_lead_days）**：7天（此為已知資料，非排程計算的一部分）   - **其他文件**：未提供具體工期資料，僅有依賴關係與系統負載資訊，與排程計算無直接關聯    ---  ### 未知與硬性限制   - **排程計算是否符合12天限制**：需計算任務A與B的總工期   - **是否有其他任務影響總工期**：目前資料中未提及   - **是否允許任務並行**：任務B必須等任務A完成才能開始，因此為順序執行   - **是否有其他硬性限制**（如預算、期限、禁止事項）：文件中未提，目前假設無其他限制   

## 產能（capacity）
- HTTP 狀態：200；耗時：88.55s
- reasoning 狀態：success；reply_source：llm_phrased
- advice_verify.status：extraction_invalid；rounds：0；llm_calls：1；pipeline elapsed_s：44.78；final_candidate：original；m7_passed：True
- 回覆前 400 字：

  > ### 核心問題   評估供應商的產線產能是否足夠在30天內完成3000件產品的生產，以確保準時交貨。  ---  ### 已知事實   - 供應商每日可生產：100件   - 需求：3000件   - 交期：30天   - 供應商前置交期（lead time）：7天（但此為供應商交期，非生產交期，與生產能力無直接關係）  ---  ### 未知與資料不足   - 無法得知供應商是否已開始生產、是否已安排生產排程、是否已有在途訂單、是否能調整產能、是否會有設備故障或人手不足等問題。   - 無法得知是否為「連續生產」或「非連續生產」（例如是否會有休息日、設備維護等）。   - 無法得知是否為「單一產線」或「多條產線」，是否可以同時生產，是否會有排程限制。  ---  ### 硬性限制與衝突   - **交期限制**：必須在30天內完成3000件。   - **生產能力限制**：每日100件

## 無違規控制（no concrete numbers）
- HTTP 狀態：200；耗時：84.4s
- reasoning 狀態：success；reply_source：llm_phrased
- advice_verify.status：no_violation；rounds：0；llm_calls：1；pipeline elapsed_s：36.485；final_candidate：original；m7_passed：True
  - round 0: {'PASS': 0, 'VIOLATION': 0, 'UNKNOWN': 1}；violations: []
- 回覆前 400 字：

  > ### 核心問題   供應商交期延誤的風險可能影響整體專案進度，需評估風險程度與應對方向。  ---  ### 已知事實與未知   **已知：**   - 供應商目前交期延誤（但無具體延誤天數）   - 當前供應商交期為 7 天（supplier_lead_days = 7）   - 專案中與供應商相關的任務包括：     - 驅動器／機構設計（影響馬達與電源）     - 驅動器影響韌體     - 電源影響配線     - 整合與回歸測試依賴各設計    **未知：**   - 供應商延誤具體天數   - 延誤對各子任務的影響程度（如是否需要重新設計、測試等）   - 是否有備用供應商或替代方案   - 驅動器／機構設計是否已確定，是否能快速調整   - 響應時間與修正成本    ---  ### 硬性限制與衝突   - **硬性限制：**     - 整合與回歸測試需依賴各設計（設計
