Attribute VB_Name = "ExportForDrawings"
' ExportForDrawings - dump everything needed to make part drawings from a SolidWorks assembly.
'
' HOW TO RUN
'   1. Open the TOP-LEVEL assembly (saved, fully loaded) and make it the active window.
'   2. Tools > Macro > New... > save as ExportForDrawings.swp (anywhere).
'      In the VBA editor: delete everything in the module, paste this whole file (or File > Import File...
'      this .bas and delete the empty module), then press F5 (or Run > Run Sub/UserForm, pick "main").
'   3. When it finishes, a message box gives the output folder, next to the assembly file:
'         Claude_Export_<date>\
'            parts_list.csv          one row per unique part / sub-assembly: qty, material, mass, size, sheet metal...
'            features.txt            every feature and dimension value (inches / degrees), Hole Wizard data,
'                                    sheet metal settings; assembly-level cuts flagged
'            step\<part>.step        one STEP per unique part (Toolbox fasteners skipped)
'            flat\<part>.dxf         flat pattern for each sheet-metal part
'            <assembly>_ASSEMBLY.step   the whole assembly, everything in position
'   4. Right-click the folder > Send to > Compressed (zipped) folder, and upload the zip.
'
' It only reads the models and writes new files; it does not change or save your parts.
Option Explicit

Const IN_PER_M As Double = 39.3700787
Const LB_PER_KG As Double = 2.20462262

Dim swApp As Object
Dim fso As Object
Dim outDir As String
Dim ft As Object          ' features.txt
Dim nFail As Long
Dim failLog As String

Sub main()
    Set swApp = Application.SldWorks
    Set fso = CreateObject("Scripting.FileSystemObject")

    Dim topDoc As Object
    Set topDoc = swApp.ActiveDoc
    If topDoc Is Nothing Then MsgBox "Open the top-level assembly first.": Exit Sub
    If topDoc.GetType <> 2 Then MsgBox "The active document must be an assembly (.SLDASM).": Exit Sub
    If topDoc.GetPathName = "" Then MsgBox "Save the assembly first.": Exit Sub

    outDir = fso.GetParentFolderName(topDoc.GetPathName) & "\Claude_Export_" & Format(Now, "yyyymmdd_hhnn")
    MakeFolder outDir
    MakeFolder outDir & "\step"
    MakeFolder outDir & "\flat"

    topDoc.ResolveAllLightWeightComponents False

    ' ---- unique components and quantities (all levels) ----
    Dim comps As Variant
    comps = topDoc.GetComponents(False)
    Dim qty As Object, compOf As Object
    Set qty = CreateObject("Scripting.Dictionary")
    Set compOf = CreateObject("Scripting.Dictionary")
    Dim i As Long, c As Object, key As String
    If Not IsEmpty(comps) Then
        For i = 0 To UBound(comps)
            Set c = comps(i)
            If Not c.IsSuppressed Then
                key = LCase(c.GetPathName) & "|" & c.ReferencedConfiguration
                If qty.Exists(key) Then
                    qty(key) = qty(key) + 1
                Else
                    qty.Add key, 1
                    compOf.Add key, c
                End If
            End If
        Next
    End If

    Dim csv As Object
    Set csv = fso.CreateTextFile(outDir & "\parts_list.csv", True, True)
    csv.WriteLine "File,Configuration,Qty,Type,Toolbox,ExcludedFromBOM,Material,Mass_lb,BBox_X_in,BBox_Y_in,BBox_Z_in," & _
                  "SheetMetal,Thickness_in,BendRadius_in,KFactor,STEP_exported,CustomProperties,Path"
    Set ft = fso.CreateTextFile(outDir & "\features.txt", True, True)
    ft.WriteLine "Feature / dimension dump from " & topDoc.GetPathName & "   (" & Now & ")"
    ft.WriteLine "Lengths in inches, angles in degrees."

    ' top assembly itself (assembly-level features)
    DumpAssembly topDoc, topDoc.ConfigurationManager.ActiveConfiguration.Name, "TOP ASSEMBLY"

    Dim k As Variant, doc As Object, cfg As String, row As String
    For Each k In compOf.Keys
        Set c = compOf(k)
        cfg = c.ReferencedConfiguration
        Set doc = c.GetModelDoc2
        If doc Is Nothing Then
            nFail = nFail + 1
            failLog = failLog & vbCrLf & "could not load: " & c.GetPathName
            csv.WriteLine Q(fso.GetFileName(c.GetPathName)) & "," & Q(cfg) & "," & qty(k) & ",NOT LOADED,,,,,,,,,,,,,," & Q(c.GetPathName)
        ElseIf doc.GetType = 2 Then
            csv.WriteLine Q(fso.GetFileName(c.GetPathName)) & "," & Q(cfg) & "," & qty(k) & ",Assembly,,," & _
                          ",,,,,,,,,," & Q(CustomProps(doc, cfg)) & "," & Q(c.GetPathName)
            DumpAssembly doc, cfg, "SUB-ASSEMBLY"
        Else
            row = PartRow(doc, c, cfg, qty(k))
            csv.WriteLine row
        End If
    Next
    csv.Close

    ' whole assembly in position
    Dim e As Long, w As Long
    topDoc.Extension.SaveAs outDir & "\" & SafeName(fso.GetBaseName(topDoc.GetPathName)) & "_ASSEMBLY.step", 0, 3, Nothing, e, w

    ft.Close
    Dim msg As String
    msg = "Done: " & compOf.Count & " unique components exported to" & vbCrLf & outDir & vbCrLf & vbCrLf & _
          "Zip that folder (right-click > Send to > Compressed folder) and upload it."
    If nFail > 0 Then msg = msg & vbCrLf & vbCrLf & nFail & " problem(s):" & failLog
    MsgBox msg
End Sub

' ---------------------------------------------------------------------------------------------
Function PartRow(doc As Object, c As Object, cfg As String, n As Long) As String
    On Error Resume Next
    Dim path As String, base As String, isTb As Boolean
    path = c.GetPathName
    base = SafeName(fso.GetBaseName(path))
    If doc.GetConfigurationCount > 1 Then base = base & "__" & SafeName(cfg)
    isTb = (doc.Extension.ToolboxPartType <> 0)
    Err.Clear

    ' switch to the referenced configuration if needed (restored at the end)
    Dim oldCfg As String, switched As Boolean
    oldCfg = doc.ConfigurationManager.ActiveConfiguration.Name
    If doc.GetConfigurationCount > 1 And oldCfg <> cfg Then doc.ShowConfiguration2 cfg: switched = True

    Dim mat As String, db As String
    mat = doc.GetMaterialPropertyName2(cfg, db)
    If mat = "" Then mat = "(none)"

    Dim massLb As String, mp As Object
    Set mp = doc.Extension.CreateMassProperty
    If Not mp Is Nothing Then massLb = Format(mp.Mass * LB_PER_KG, "0.000")

    Dim bx As Variant, bxs As String
    bx = doc.GetPartBox(True)
    If IsArray(bx) Then
        bxs = Format((bx(3) - bx(0)) * IN_PER_M, "0.000") & "," & Format((bx(4) - bx(1)) * IN_PER_M, "0.000") & "," & _
              Format((bx(5) - bx(2)) * IN_PER_M, "0.000")
    Else
        bxs = ",,"
    End If

    ' sheet metal parameters
    Dim smf As Object, f As Object, smText As String
    smText = "No,,,"
    Set f = doc.FirstFeature
    Do While Not f Is Nothing
        If f.GetTypeName2 = "SheetMetal" Then
            Set smf = f.GetDefinition
            Dim kf As String
            kf = ""
            kf = Format(smf.KFactor, "0.000")
            smText = "Yes," & Format(smf.Thickness * IN_PER_M, "0.0000") & "," & Format(smf.BendRadius * IN_PER_M, "0.0000") & "," & kf
            Exit Do
        End If
        Set f = f.GetNextFeature
    Loop
    Err.Clear

    ' STEP (skip Toolbox fasteners)
    Dim ok As Boolean, e As Long, w As Long
    If Not isTb Then
        ok = doc.Extension.SaveAs(outDir & "\step\" & base & ".step", 0, 3, Nothing, e, w)
        If Not ok Or Err.Number <> 0 Then
            nFail = nFail + 1
            failLog = failLog & vbCrLf & "STEP export failed: " & base
            Err.Clear
        End If
    End If

    ' flat pattern DXF for sheet metal
    If Left(smText, 3) = "Yes" Then
        Dim alignment As Variant, views As Variant
        doc.ExportToDWG2 outDir & "\flat\" & base & ".dxf", path, 1, True, alignment, False, False, 1, views
        If Err.Number <> 0 Then
            failLog = failLog & vbCrLf & "flat pattern DXF failed (I can flatten it myself): " & base
            Err.Clear
        End If
    End If

    ' feature / dimension dump
    ft.WriteLine ""
    ft.WriteLine String(90, "=")
    ft.WriteLine "PART: " & fso.GetFileName(path) & "   config: " & cfg & "   qty: " & n & IIf(isTb, "   (Toolbox)", "")
    ft.WriteLine "material: " & mat & "   mass: " & massLb & " lb"
    ft.WriteLine String(90, "=")
    If Not isTb Then
        Set f = doc.FirstFeature
        Do While Not f Is Nothing
            DumpFeature f, 0
            Set f = f.GetNextFeature
        Loop
    End If

    If switched Then doc.ShowConfiguration2 oldCfg

    PartRow = Q(fso.GetFileName(path)) & "," & Q(cfg) & "," & n & ",Part," & IIf(isTb, "Yes", "No") & "," & _
              IIf(c.ExcludeFromBOM, "Yes", "No") & "," & Q(mat) & "," & massLb & "," & bxs & "," & smText & "," & _
              IIf(isTb, "No (Toolbox)", IIf(ok, "Yes", "FAILED")) & "," & Q(CustomProps(doc, cfg)) & "," & Q(path)
End Function

' ---------------------------------------------------------------------------------------------
Sub DumpAssembly(doc As Object, cfg As String, label As String)
    On Error Resume Next
    ft.WriteLine ""
    ft.WriteLine String(90, "#")
    ft.WriteLine label & ": " & fso.GetFileName(doc.GetPathName) & "   config: " & cfg
    ft.WriteLine "  assembly-level features (cuts / holes here are NOT in the part files unless propagated):"
    ft.WriteLine String(90, "#")
    Dim f As Object, t As String
    Set f = doc.FirstFeature
    Do While Not f Is Nothing
        t = f.GetTypeName2
        Select Case t
            Case "ICE", "HoleWzd", "HoleSeries", "Cut", "CutExtrude", "RevCut", "SweepCut", "Fillet", "Chamfer", _
                 "AsmHole", "SimpleHole", "WeldBead", "LPattern", "CirPattern", "MirrorPattern"
                ft.WriteLine "  !! " & f.Name & " [" & t & "]"
                DumpFeature f, 2
        End Select
        Set f = f.GetNextFeature
    Loop
End Sub

Sub DumpFeature(f As Object, depth As Long)
    On Error Resume Next
    Dim t As String, pad As String
    t = f.GetTypeName2
    Select Case t
        Case "MaterialFolder", "HistoryFolder", "SensorFolder", "DocsFolder", "DetailCabinet", "CommentsFolder", _
             "FavoriteFolder", "SelectionSetFolder", "EnvFolder", "InkMarkupFolder", "EqnFolder", "OriginProfileFeature", _
             "AmbientLight", "DirectionLight", "PointLight", "SpotLight", "MateGroup", "Attribute", "BlockFolder", _
             "SolidBodyFolder", "SurfaceBodyFolder", "CutListFolder", "SubWeldFolder", "MarkupCommentFolder", "SketchHole"
            Exit Sub
    End Select
    pad = String(depth * 2, " ")
    ft.WriteLine pad & f.Name & " [" & t & "]" & IIf(f.IsSuppressed, "  (suppressed)", "")

    ' dimensions owned by this feature / sketch
    Dim dd As Object, d As Object
    Set dd = f.GetFirstDisplayDimension
    Do While Not dd Is Nothing
        Set d = dd.GetDimension2(0)
        If d Is Nothing Then Set d = dd.GetDimension
        If Not d Is Nothing Then
            If d.GetType = 2 Then
                ft.WriteLine pad & "    " & d.FullName & " = " & Format(d.SystemValue * 180 / 3.14159265358979, "0.00") & " deg"
            Else
                ft.WriteLine pad & "    " & d.FullName & " = " & Format(d.SystemValue * IN_PER_M, "0.0000") & " in"
            End If
        End If
        Set dd = f.GetNextDisplayDimension(dd)
    Loop
    Err.Clear

    ' Hole Wizard details
    If t = "HoleWzd" Then
        Dim h As Object
        Set h = f.GetDefinition
        If Not h Is Nothing Then
            ft.WriteLine pad & "    HOLE: std=" & h.Standard2 & "  size=" & h.FastenerSize & "  type=" & h.Type & _
                         "  dia=" & Format(h.HoleDiameter * IN_PER_M, "0.0000") & " in  depth=" & Format(h.HoleDepth * IN_PER_M, "0.0000") & _
                         " in  thread dia=" & Format(h.ThreadDiameter * IN_PER_M, "0.0000") & " in"
        End If
        Err.Clear
    End If

    ' sheet metal parameters
    If t = "SheetMetal" Then
        Dim s As Object
        Set s = f.GetDefinition
        If Not s Is Nothing Then
            ft.WriteLine pad & "    SHEET METAL: t=" & Format(s.Thickness * IN_PER_M, "0.0000") & " in  bend R=" & _
                         Format(s.BendRadius * IN_PER_M, "0.0000") & " in  K=" & s.KFactor
        End If
        Err.Clear
    End If

    ' children (sketches under extrudes, etc.)
    Dim sf As Object
    Set sf = f.GetFirstSubFeature
    Do While Not sf Is Nothing
        DumpFeature sf, depth + 1
        Set sf = sf.GetNextSubFeature
    Loop
End Sub

' ---------------------------------------------------------------------------------------------
Function CustomProps(doc As Object, cfg As String) As String
    On Error Resume Next
    Dim s As String
    s = PropsFrom(doc.Extension.CustomPropertyManager(""))
    Dim sc As String
    sc = PropsFrom(doc.Extension.CustomPropertyManager(cfg))
    If sc <> "" Then s = s & IIf(s <> "", "; ", "") & sc
    CustomProps = s
End Function

Function PropsFrom(cpm As Object) As String
    On Error Resume Next
    If cpm Is Nothing Then Exit Function
    Dim names As Variant, j As Long, v As String, r As String, s As String
    names = cpm.GetNames
    If IsEmpty(names) Then Exit Function
    For j = 0 To UBound(names)
        cpm.Get4 names(j), False, v, r
        s = s & IIf(s <> "", "; ", "") & names(j) & "=" & r
    Next
    PropsFrom = s
End Function

Function Q(s As String) As String
    Q = """" & Replace(s, """", """""") & """"
End Function

Function SafeName(s As String) As String
    Dim bad As Variant, b As Variant
    bad = Array("\", "/", ":", "*", "?", """", "<", ">", "|", "^")
    SafeName = s
    For Each b In bad
        SafeName = Replace(SafeName, b, "_")
    Next
End Function

Sub MakeFolder(p As String)
    If Not fso.FolderExists(p) Then fso.CreateFolder p
End Sub
