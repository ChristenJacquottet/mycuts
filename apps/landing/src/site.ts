// Addresses outside this page. Site paths are relative, so they hold under any project path.
export const repo = "https://github.com/ChristenJacquottet/mycuts";
export const installGuide = `${repo}#install-and-build-your-own`;
export const explorer = "./kits/";
export const plansZip = (width: number) => `./downloads/mycuts-riser-${width}.zip`;

/** The kit explorer was the front page until this page replaced it. Its shared links, such as
 * `#riser-450/sheet`, still arrive here. Returns where they live now, or null for other links. */
export function movedExplorerLink(hash: string): string | null {
  return /^#riser-[a-z0-9-]+(\/[a-z]+)?$/.test(hash) ? explorer + hash : null;
}
