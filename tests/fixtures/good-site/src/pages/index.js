import Head from "next/head";

export default function Home() {
  return (
    <main>
      <Head>
        <title>Free hackathons for nonprofits - Example Hack</title>
        <meta name="description" content="Teams build free software for nonprofits over one weekend. Apply by March 1." />
        <meta property="og:title" content="Free hackathons for nonprofits - Example Hack" />
        <meta property="og:type" content="website" />
        <meta property="og:url" content="https://example.org/" />
        <meta property="og:image" content="https://example.org/share-home.png" />
        <meta property="og:image:alt" content="Teams working at last year event" />
      </Head>
      <h1>Free software for nonprofits, built in a weekend</h1>
    </main>
  );
}
