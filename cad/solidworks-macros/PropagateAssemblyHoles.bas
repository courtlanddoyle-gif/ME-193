' PropagateAssemblyHoles
' Turns on "Propagate feature to parts" for every assembly-level cut / hole
' feature in the active assembly, so the holes are written into the part files
' (e.g. the wood board), then rebuilds and saves the assembly + referenced parts.
'
' Each feature keeps its existing Feature Scope (the parts it cuts). Features that
' are already propagated, or that are suppressed, are skipped.
'
' HOW TO USE
'   1. Back up first: File > Pack and Go to a copy of the folder.
'   2. Open the assembly (fully resolved, not Lightweight / Large Design Review).
'   3. Tools > Macro > New..., save as PropagateAssemblyHoles.swp
'   4. Delete everything in the editor, paste this whole file, then Run (F5).
'   5. Read the summary box, then open the wood part to check the holes.
'
' Handles: Extruded Cut, Hole Wizard, Simple Hole, and Revolved Cut assembly features.

Option Explicit

Const swDocASSEMBLY As Long = 2
Const swSaveAsOptions_Silent As Long = 1
Const swSaveAsOptions_SaveReferenced As Long = 4

Sub main()
    Dim swApp As Object
    Dim swModel As Object
    Dim swFeat As Object
    Dim swDef As Object
    Dim typeName As String
    Dim kind As String
    Dim done As String, skipped As String, failed As String
    Dim nDone As Long, nSkip As Long, nFail As Long

    Set swApp = Application.SldWorks
    Set swModel = swApp.ActiveDoc
    If swModel Is Nothing Then
        MsgBox "Open the assembly first.", vbExclamation
        Exit Sub
    End If
    If swModel.GetType <> swDocASSEMBLY Then
        MsgBox "The active document is not an assembly.", vbExclamation
        Exit Sub
    End If

    Set swFeat = swModel.FirstFeature
    Do While Not swFeat Is Nothing
        typeName = swFeat.GetTypeName2
        kind = ""
        Select Case typeName
            Case "ICE": kind = "Extruded Cut"
            Case "HoleWzd", "AdvHoleWzd": kind = "Hole Wizard"
            Case "HoleSimple", "SimpleHole": kind = "Simple Hole"
            Case "RevCut": kind = "Revolved Cut"
        End Select

        If kind <> "" Then
            If IsSuppressed(swFeat) Then
                nSkip = nSkip + 1
                skipped = skipped & "  " & swFeat.Name & " (suppressed)" & vbCrLf
            Else
                Set swDef = swFeat.GetDefinition
                If swDef Is Nothing Then
                    nFail = nFail + 1
                    failed = failed & "  " & swFeat.Name & " (no definition)" & vbCrLf
                ElseIf swDef.PropagateFeatureToParts Then
                    nSkip = nSkip + 1
                    skipped = skipped & "  " & swFeat.Name & " (already propagated)" & vbCrLf
                ElseIf swDef.AccessSelections(swModel, Nothing) Then
                    swDef.PropagateFeatureToParts = True
                    If swFeat.ModifyDefinition(swDef, swModel, Nothing) Then
                        nDone = nDone + 1
                        done = done & "  " & swFeat.Name & " (" & kind & ")" & vbCrLf
                    Else
                        swDef.ReleaseSelectionAccess
                        nFail = nFail + 1
                        failed = failed & "  " & swFeat.Name & " (SolidWorks rejected the change)" & vbCrLf
                    End If
                Else
                    nFail = nFail + 1
                    failed = failed & "  " & swFeat.Name & " (could not access selections)" & vbCrLf
                End If
            End If
        End If
        Set swFeat = swFeat.GetNextFeature
    Loop

    If nDone > 0 Then
        swModel.ForceRebuild3 False
        Dim errs As Long, warns As Long
        swModel.Save3 swSaveAsOptions_Silent + swSaveAsOptions_SaveReferenced, errs, warns
    End If

    MsgBox "Propagated: " & nDone & vbCrLf & done & vbCrLf & _
           "Skipped: " & nSkip & vbCrLf & skipped & vbCrLf & _
           "Failed: " & nFail & vbCrLf & failed & vbCrLf & _
           IIf(nDone > 0, "Assembly and parts saved. Open the part(s) to check the holes.", "Nothing changed."), _
           vbInformation, "Propagate assembly holes"
End Sub

Private Function IsSuppressed(swFeat As Object) As Boolean
    Dim states As Variant
    states = swFeat.IsSuppressed2(1, Empty)   ' 1 = this configuration
    IsSuppressed = False
    If IsArray(states) Then IsSuppressed = states(0)
End Function
