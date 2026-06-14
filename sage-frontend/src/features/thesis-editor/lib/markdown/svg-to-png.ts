const DEFAULT_WIDTH = 800
const DEFAULT_HEIGHT = 600
const VIEWBOX_PARTS = 4

interface SvgDimensions {
  svgElement: Element
  width: number
  height: number
}

const isValidSize = (value: number): boolean => !Number.isNaN(value) && value > 0

const viewBoxSize = (svgElement: Element): { width: number; height: number } | null => {
  const viewBox = svgElement.getAttribute("viewBox")
  if (viewBox == null) return null
  const values = viewBox.split(" ").map(Number)
  if (values.length !== VIEWBOX_PARTS) return null
  const [, , width, height] = values
  return { width, height }
}

// Resolve the natural pixel size of a mermaid SVG: prefer width/height attrs,
// fall back to the viewBox, then to a sensible default for canvas rasterizing.
export const getSvgDimensions = (svgString: string): SvgDimensions => {
  const parser = new DOMParser()
  const svgDoc = parser.parseFromString(svgString, "image/svg+xml")
  const svgElement = svgDoc.documentElement as Element | null

  if (svgElement == null) {
    throw new Error("Invalid SVG content: no document element")
  }
  if (svgElement.tagName.toLowerCase() !== "svg") {
    throw new Error("Invalid SVG content: not an SVG element")
  }

  const attrWidth = parseFloat(svgElement.getAttribute("width") ?? "")
  const attrHeight = parseFloat(svgElement.getAttribute("height") ?? "")
  if (isValidSize(attrWidth) && isValidSize(attrHeight)) {
    return { svgElement, width: attrWidth, height: attrHeight }
  }

  const fromViewBox = viewBoxSize(svgElement)
  if (fromViewBox != null && isValidSize(fromViewBox.width) && isValidSize(fromViewBox.height)) {
    return { svgElement, width: fromViewBox.width, height: fromViewBox.height }
  }

  return { svgElement, width: DEFAULT_WIDTH, height: DEFAULT_HEIGHT }
}

const ensureXmlns = (svg: string): string =>
  svg.includes("xmlns=")
    ? svg
    : svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"')

const svgDataUrl = (svgElement: Element): string => {
  const serialized = new XMLSerializer().serializeToString(svgElement)
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(ensureXmlns(serialized))}`
}

const rasterize = async (dims: SvgDimensions, filename: string): Promise<File> =>
  await new Promise<File>((resolve, reject) => {
    const { svgElement, width, height } = dims
    const canvas = document.createElement("canvas")
    canvas.width = width
    canvas.height = height

    const ctx = canvas.getContext("2d")
    if (ctx == null) {
      reject(new Error("Failed to get canvas context"))
      return
    }

    ctx.imageSmoothingEnabled = true
    ctx.imageSmoothingQuality = "high"
    // Flatten onto white so transparent SVG areas don't become black in the PNG.
    ctx.fillStyle = "white"
    ctx.fillRect(0, 0, width, height)

    const img = new Image()
    img.onload = () => {
      try {
        ctx.drawImage(img, 0, 0)
        canvas.toBlob((blob) => {
          if (blob == null) {
            reject(new Error("Failed to convert SVG to PNG"))
            return
          }
          resolve(new File([blob], filename, { type: "image/png" }))
        }, "image/png")
      } catch (err) {
        reject(err instanceof Error ? err : new Error(String(err)))
      }
    }
    img.onerror = () => reject(new Error("Failed to load SVG image"))
    img.src = svgDataUrl(svgElement)
  })

// Rasterize an SVG string to a PNG File at its natural size, on a white canvas.
export const svgToFile = async (svgString: string, filename: string): Promise<File> =>
  await rasterize(getSvgDimensions(svgString), filename)
